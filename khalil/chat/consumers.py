import json
from json.decoder import JSONDecodeError
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.shortcuts import get_object_or_404
from .models import *
from .serializers import *

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        auth_error = self.scope.get("auth_error")
        self.private_rooms = dict()
        self.group_rooms = dict()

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
        

    @database_sync_to_async
    def validate_and_save_private_message(self, data):
        serializer = PrivateMessageSerializer(data = data)
            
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

    async def receive(self, text_data = None):
        try: 
            data = json.loads(text_data)
            type = data.get('type')

            if type == 'chat.private_message.new':
                await self.private_sent_message_handler(data=data.get('data'))
            
            elif type == 'chat.group_message.new':
                await self.group_sent_message_handler(data.get('data'))
            
            elif type == 'chat.group_settings.update':
                await self.group_updated_settings_handler(data.get('data'))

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
        serializer = GroupMessageSerializer(data = data)
            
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

    async def group_recieved_message_handler(self, data: dict):
        if data['event']['sender_channel_name'] == self.channel_name:
            return

        data.get('event', {}).pop('sender_channel_name', None)

        await self.send(text_data= json.dumps({
            'type': 'chat.group_chat.new_message',
            'data': data['event']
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


    async def group_updated_settings_handler(data: dict):
        pass
    
            