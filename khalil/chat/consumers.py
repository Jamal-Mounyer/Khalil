import json
from json.decoder import JSONDecodeError
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import *
from .serializers import *
from accounts.models import CustomUser, UserBlockList

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        auth_error = self.scope.get("auth_error")
        self.private_rooms = dict()
        self.group_rooms = dict()
        self.user_room = None

        if auth_error:
            await self.accept()

            await self.send(
                text_data=json.dumps(
                    {
                        'type': 'error',
                        'error': {
                            'code': 'Authentication error',
                            'message': auth_error
                        }
                    }
                )
            )

            await self.close()
            return

        self.user = self.scope['user']

        @database_sync_to_async
        def get_private_chats():
            return list(PrivateChat.objects.
                        filter(Q(first_side=self.user) | Q(second_side=self.user)))
        
        @database_sync_to_async
        def get_group_chats():
            chat_ids = GroupMember.objects.filter(
                                                    user=self.user
                                                ).values_list('chat', flat=True)
            groups = GroupChat.objects.filter(id__in=chat_ids)
            return list(groups)


        for private_chat in await get_private_chats():
            self.private_rooms[private_chat.pk] = f'private_chat_{private_chat.pk}'
            await self.channel_layer.group_add(
                self.private_rooms[private_chat.pk],
                channel = self.channel_name
            )

        for group_chat in await get_group_chats():
            self.group_rooms[group_chat.id] = f'group_chat_{group_chat.id}'
            await self.channel_layer.group_add(
                self.group_rooms[group_chat.id],
                channel = self.channel_name
            ) 

        self.user_room = f'user_{self.user.id}'
        await self.channel_layer.group_add(self.user_room, self.channel_name)

        await self.accept()

        await self.send(text_data=json.dumps({
            'type': 'chat.subscribed',
            'data': {
                'private_chat_rooms': dict(self.private_rooms),
                'group_chat_rooms': dict(self.group_rooms)
            } 
        }))

    async def disconnect(self, close_code):
        for private_room_name in self.private_rooms.values():
            await self.channel_layer.group_discard(
                private_room_name,
                self.channel_name
            )

        for group_room_name in self.group_rooms.values():
            await self.channel_layer.group_discard(
                group_room_name,
                self.channel_name
            )

        if self.user_room:
            await self.channel_layer.group_discard(
                self.user_room,
                self.channel_name
            )
        

    @database_sync_to_async
    def validate_and_save_private_message(self, data):
        from accounts.models import UserSettings, UserContactList
        
        chat_id = data.get('chat')
        sender_id = data.get('sender')
        
        try:
            chat = PrivateChat.objects.get(id=chat_id)
            sender = CustomUser.objects.get(id=sender_id)
            
            if chat.first_side.id == sender_id:
                recipient = chat.second_side
            else:
                recipient = chat.first_side
            
            try:
                recipient_settings = UserSettings.objects.get(user_id=recipient)
                if recipient_settings.is_only_contact_chat:
                    if not UserContactList.objects.filter(owner_id=recipient, contact_user_id=sender).exists():
                        return {
                            "success": False,
                            "errors": {"permission": "This user does not allow you to send him messages."}
                        }
            except UserSettings.DoesNotExist:
                pass

            if UserBlockList.objects.filter(owner_id=recipient, blocked_user_id=sender).exists():
                return {
                    "success": False,
                    "errors": {"permission": "You are blocked by this user and cannot send messages."}
                }

            serializer = PrivateMessageSerializer(data=data)
                
            if serializer.is_valid():
                serializer.save()
                return {
                    "success": True,
                    "data": serializer.data
                }
            else:
                return {
                    "success": False,
                    "errors": serializer.errors
                }
                
        except (PrivateChat.DoesNotExist, CustomUser.DoesNotExist):
            return {
                "success": False,
                "errors": {"chat": "Invalid chat or sender."}
            }

    async def receive(self, text_data = None):
        try: 
            data = json.loads(text_data)
            type = data.get('type')

            if type == 'chat.private_message.new':
                await self.private_sent_message_handler(data=data.get('data'))
            
            elif type == 'chat.group_message.new':
                await self.group_sent_message_handler(data.get('data'))
            
            elif type == 'chat.group_settings.update':
                await self.group_settings_updated_handler(data.get('data'))

            else:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'error': {
                        'code': 'Undefined type',
                        'message': f'Type: {type} is not defined.'
                    }
                }))

        except JSONDecodeError as e:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'error':{
                    'code': type(e),
                    'message': e.msg
                }
            }))
        
        # except:
        #     await self.send(text_data=json.dumps({
        #         'type': 'error',
        #         'error':{
        #             'code': 'Bad request',
        #             'message': 'Data is not correct.'
        #         }
        #     }))
        
    async def private_sent_message_handler(self, data: dict):
        content = data.get('content')
        replied_to_message_id = data.get('reply_to_message')
        chat_id = data.get('chat_id')
        sender_id = data.get('sender_id')

        result = await self.validate_and_save_private_message({'chat': chat_id,
                                                    'sender': sender_id, 
                                                    'reply_to_message': replied_to_message_id,
                                                    'content': content})
        

        if result['success']:
            event: dict = {x: y for x,y in result['data'].items()}
            event['sender_channel_name'] = self.channel_name

            await self.channel_layer.group_send(
                self.private_rooms[chat_id], 
                {
                    'type': 'private_recieved_message_handler',
                    'event': event                  
                }
            )

            await self.send(text_data=json.dumps({
                'type': 'chat.private_message.sent',
                'data': result['data']
            }))

        else:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'error': {
                    'code': 'Validation error',
                    'message': result['errors']
                }
            }))

    async def private_recieved_message_handler(self, data: dict):
        if data['event']['sender_channel_name'] == self.channel_name:
            return

        data.get('event', {}).pop('sender_channel_name', None)

        await self.send(text_data= json.dumps({
            'type': 'chat.private_chat.new_message',
            'data': data['event']
        }))

    @database_sync_to_async
    def validate_and_save_group_message(self, data):
        group_id = data.get('group')
        sender_id = data.get('sender')

        try:
            group = GroupChat.objects.get(id=group_id)
            sender = CustomUser.objects.get(id=sender_id)

            if GroupSettings.objects.filter(group=group, is_only_admins_chat=True).exists():
                member = GroupMember.objects.filter(chat=group, user=sender).first()
                if not member or member.role != 'group admin':
                    return {
                        "success": False,
                        "errors": {"permission": "Only group admins may send messages in this group."}
                    }

            serializer = GroupMessageSerializer(data=data)
            
            if serializer.is_valid():
                serializer.save()
                return {
                    "success": True,
                    "data": serializer.data
                }

            else:
                return {
                    "success": False,
                    "errors": serializer.errors
                }
        except (GroupChat.DoesNotExist, CustomUser.DoesNotExist):
            return {
                "success": False,
                "errors": {"group": "Invalid group or sender."}
            }

    async def group_recieved_message_handler(self, data: dict):
        if data['event']['sender_channel_name'] == self.channel_name:
            return

        data.get('event', {}).pop('sender_channel_name', None)

        await self.send(text_data= json.dumps({
            'type': 'chat.group_chat.new_message',
            'data': data['event']
        }))


    async def group_settings_updated_handler(self, event: dict):
        await self.send(text_data=json.dumps({
            'type': 'chat.group_settings.updated',
            'data': {
                **event.get('settings', {})
            }
        }))


    async def chat_new_room(self, event: dict):
        room_type = event.get('room_type')
        room_id = event.get('room_id')

        if room_type == 'private':
            room_name = f'private_chat_{room_id}'
            if room_id not in self.private_rooms:
                self.private_rooms[room_id] = room_name
                await self.channel_layer.group_add(room_name, self.channel_name)

        elif room_type == 'group':
            room_name = f'group_chat_{room_id}'
            if room_id not in self.group_rooms:
                self.group_rooms[room_id] = room_name
                await self.channel_layer.group_add(room_name, self.channel_name)

        await self.send(text_data=json.dumps({
            'type': 'chat.room_added',
            'data': {
                'room_type': room_type,
                'room_id': room_id,
                'room_name': room_name
            }
        }))


    async def group_sent_message_handler(self, data: dict):
        content = data.get('content')
        replied_to_message_id = data.get('reply_to_message')
        chat_id = data.get('chat_id')
        sender_id = data.get('sender_id')

        result = await self.validate_and_save_group_message({'group': chat_id,
                                                    'sender': sender_id, 
                                                    'reply_to_message': replied_to_message_id,
                                                    'content': content})
        
        if result['success']:
            event: dict = {x: y for x,y in result['data'].items()}
            event['sender_channel_name'] = self.channel_name

            await self.channel_layer.group_send(
                self.group_rooms[chat_id], 
                {
                    'type': 'group_recieved_message_handler',
                    'event': event                  
                }
            )

            await self.send(text_data=json.dumps({
                'type': 'chat.group_message.sent',
                'data': result['data']
            }))

        else:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'error': {
                    'code': 'Validation error',
                    'message': result['errors']
                }
            }))
            