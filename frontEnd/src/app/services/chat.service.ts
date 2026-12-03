import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, BehaviorSubject, Subject, forkJoin, of } from 'rxjs';
import { webSocket, WebSocketSubject } from 'rxjs/webSocket';
import { AuthService } from './auth.service';
import { ChatApiService } from './chat-api.service';

export interface Chat {
  id: number;
  first_side: number;
  second_side: number;
  created_at: string;
  opposite_user?: any;
  last_message?: string;
  profile_image?: string;
}

export interface Message {
  id?: number;
  chat: number;
  sender: number;
  sender_username?: string;
  content: string;
  created_at?: string;
  reply_to_message?: number | null;
}

export interface GroupChat {
  id: number;
  group_name: string;
  type: string;
  created_at: string;
  created_by?: number;
  settings?: any;
  group_icon?: string;
  group_icon_url?: string;
}

@Injectable({
  providedIn: 'root'
})
export class ChatService {
  private socket$!: WebSocketSubject<any>;
  private messagesSubject = new Subject<Message>();
  public messages$ = this.messagesSubject.asObservable();

  private chatsSubject = new BehaviorSubject<Chat[]>([]);
  public chats$ = this.chatsSubject.asObservable();

  private groupsSubject = new BehaviorSubject<GroupChat[]>([]);
  public groups$ = this.groupsSubject.asObservable();

  private connectionStatusSubject = new BehaviorSubject<boolean>(false);
  public connectionStatus$ = this.connectionStatusSubject.asObservable();

  private joinedGroupIdsSubject = new BehaviorSubject<number[]>([]);
  public joinedGroupIds$ = this.joinedGroupIdsSubject.asObservable();

  private groupSettingsSubject = new Subject<{ groupId: number, settings: any }>();
  public groupSettings$ = this.groupSettingsSubject.asObservable();

  private unreadSubject = new BehaviorSubject<Record<string, number>>({});
  public unreadCounts$ = this.unreadSubject.asObservable();
  private firstUnreadMap: Record<string, number | null> = {};
  private currentUserId: number | null = null;
  private activeChatKey: string | null = null;

  private errorsSubject = new Subject<{ code: string, message: any }>();
  public errors$ = this.errorsSubject.asObservable();

  private wsUrl = 'ws://127.0.0.1:8000/ws/chat/';

  constructor(
    private http: HttpClient,
    private authService: AuthService,
    private chatApiService: ChatApiService
  ) {
    this.authService.getProfile().subscribe(user => {
      this.currentUserId = user?.id ?? null;
      if (this.currentUserId) {
        this.fetchUnreadMessages();
      }
    });
  }

  public connect(): void {
    if (this.socket$ && !this.socket$.closed && !this.socket$.isStopped) {
      return;
    }

    const token = localStorage.getItem('access_token');
    if (!token) return;

    this.socket$ = webSocket({
      url: `${this.wsUrl}?token=${token}`,
      openObserver: {
        next: () => {
          console.log('Chat WebSocket connected');
          this.connectionStatusSubject.next(true);
        }
      },
      closeObserver: {
        next: () => {
          console.log('Chat WebSocket disconnected');
          this.connectionStatusSubject.next(false);
        }
      }
    });

    this.socket$.subscribe({
      next: (message) => this.handleMessage(message),
      error: (err) => console.error('WebSocket Error:', err),
      complete: () => console.log('WebSocket closed')
    });
  }

  private handleMessage(message: any): void {
    console.log('Chat WebSocket Message Received:', message);

    if (message.type === 'chat.subscribed') {
      const groupIds = Object.keys(message.data.group_chat_rooms || {}).map(id => Number(id));
      this.joinedGroupIdsSubject.next(groupIds);
      this.refreshChatLists();
    }
    else if (message.type === 'chat.room_added') {
      this.refreshChatLists();
      if (message.data.room_type === 'group') {
        this.joinGroupLocally(message.data.room_id);
      }
    }
    else if (message.type === 'chat.group_settings.updated') {
      const groupId = message.data.group_id || message.data.group;
      const settings = message.data;
      this.groupSettingsSubject.next({
        groupId,
        settings
      });
      this.updateGroupSettings(groupId, settings);
    }
    else if (
      message.type === 'chat.private_chat.new_message' ||
      message.type === 'chat.private_message.sent' ||
      message.type === 'chat.group_message.sent' ||
      message.type === 'chat.group_chat.new_message'
    ) {
      const normalizedMsg: Message = {
        ...message.data,
        chat: message.data.chat || message.data.group,
        sender: Number(message.data.sender)
      };
      this.messagesSubject.next(normalizedMsg);
      const isGroup = message.type.includes('group');
      this.addUnread(normalizedMsg.chat, isGroup, normalizedMsg.sender, normalizedMsg.id);
    }
    else if (message.type === 'error') {
      console.error('Backend Chat Error:', message.error);
      this.errorsSubject.next(message.error);
    }
  }

  public refreshChatLists(): void {
    this.chatApiService.fetchChatList().subscribe(chats => this.chatsSubject.next(chats));
    this.chatApiService.fetchGroupList().subscribe(groups => this.groupsSubject.next(groups));
    this.fetchUnreadMessages();
  }

  public fetchAllGroupSettings(): void {
    const groups = this.groupsSubject.value;
    if (!groups || groups.length === 0) {
      return;
    }

    const groupIds = groups.map(g => g.id);
    const requests = groupIds.map(id =>
      this.chatApiService.getGroupSettings(id)
    );

    forkJoin(requests).subscribe({
      next: (settingsArray) => {
        const settingsMap = new Map<number, any>();
        groupIds.forEach((id, index) => {
          if (settingsArray[index]) {
            settingsMap.set(id, settingsArray[index]);
          }
        });

        const currentGroups = this.groupsSubject.value;
        const updatedGroups = currentGroups.map(group => {
          const settings = settingsMap.get(group.id);
          if (!settings) return group;

          return {
            ...group,
            group_icon_url: settings.group_icon_url || group.group_icon_url,
            group_icon: settings.group_icon || group.group_icon,
            settings: { ...group.settings, ...settings }
          };
        });
        this.groupsSubject.next(updatedGroups);
      },
      error: (err) => console.error('Error fetching all group settings:', err)
    });
  }

  private updateGroupSettings(groupId: number, settings: any): void {
    const groups = this.groupsSubject.value;
    if (!groups || groups.length === 0) {
      return;
    }

    const updatedGroups = groups.map(group => {
      if (group.id !== groupId) {
        return group;
      }

      const mergedSettings = {
        ...group.settings,
        ...settings
      };

      return {
        ...group,
        ...settings,
        settings: mergedSettings
      };
    });

    this.groupsSubject.next(updatedGroups);
  }

  public sendMessage(chatId: number, senderId: number, content: string, replyToMessage: number | null = null): void {
    if (this.socket$ && !this.socket$.closed) {
      this.socket$.next({
        type: 'chat.private_message.new',
        data: {
          chat_id: Number(chatId),
          sender_id: Number(senderId),
          content: content,
          reply_to_message: replyToMessage
        }
      });
    } else {
      this.connect();
    }
  }

  public sendGroupMessage(groupId: number, senderId: number, content: string, replyToMessage: number | null = null): void {
    if (this.socket$ && !this.socket$.closed) {
      this.socket$.next({
        type: 'chat.group_message.new',
        data: {
          chat_id: Number(groupId),
          sender_id: Number(senderId),
          content: content,
          reply_to_message: replyToMessage
        }
      });
    }
  }

  public joinGroupLocally(groupId: number): void {
    const currentJoined = this.joinedGroupIdsSubject.value;
    if (!currentJoined.includes(groupId)) {
      this.joinedGroupIdsSubject.next([...currentJoined, groupId]);
    }
  }

  public getUnreadCount(chatId: number, isGroup: boolean): number {
    const key = this.getChatKey(chatId, isGroup);
    return this.unreadSubject.value[key] || 0;
  }

  public hasUnread(chatId: number, isGroup: boolean): boolean {
    return this.getUnreadCount(chatId, isGroup) > 0;
  }

  public setActiveChat(chat: any | null): void {
    if (!chat) {
      this.activeChatKey = null;
      return;
    }

    const isGroup = !!chat?.group_name;
    this.activeChatKey = this.getChatKey(chat.id, isGroup);
    this.clearUnread(chat.id, isGroup);
  }

  public clearUnread(chatId: number, isGroup: boolean): void {
    const key = this.getChatKey(chatId, isGroup);
    const unread = { ...this.unreadSubject.value };
    if (unread[key]) {
      delete unread[key];
      this.unreadSubject.next(unread);
    }
  }

  public clearFirstUnread(chatId: number, isGroup: boolean): void {
    const key = this.getChatKey(chatId, isGroup);
    delete this.firstUnreadMap[key];
  }

  public getFirstUnreadMessageId(chatId: number, isGroup: boolean): number | null {
    const key = this.getChatKey(chatId, isGroup);
    return this.firstUnreadMap[key] || null;
  }

  private addUnread(chatId: number, isGroup: boolean, senderId: number, messageId?: number): void {
    if (senderId === this.currentUserId) {
      return;
    }

    const key = this.getChatKey(chatId, isGroup);
    if (key === this.activeChatKey) {
      return;
    }

    const unread = { ...this.unreadSubject.value };
    unread[key] = (unread[key] || 0) + 1;
    this.unreadSubject.next(unread);

    if (messageId && !this.firstUnreadMap[key]) {
      this.firstUnreadMap[key] = messageId;
    }
  }

  private getChatKey(chatId: number, isGroup: boolean): string {
    return `${isGroup ? 'group' : 'dm'}:${chatId}`;
  }

  public disconnect(): void {
    if (this.socket$) {
      this.socket$.complete();
      (this.socket$ as any) = null;

    }
  }

  public fetchUnreadMessages(): void {
    if (!this.currentUserId) return;

    this.chatApiService.fetchPrivateUnreadMessages().subscribe({
      next: (unreadDMs) => {
        const currentUnread = { ...this.unreadSubject.value };
        Object.keys(currentUnread).forEach(key => {
          if (key.startsWith('dm:')) {
            delete currentUnread[key];
          }
        });
        unreadDMs.forEach(item => {
          const key = this.getChatKey(item.chat, false);
          currentUnread[key] = 1;
          this.firstUnreadMap[key] = item.first_unread_message?.id || null;
        });
        this.unreadSubject.next(currentUnread);
      },
      error: (err) => console.error('Error fetching unread DMs:', err)
    });

    this.chatApiService.fetchGroupUnreadMessages().subscribe({
      next: (unreadGroups) => {
        const currentUnread = { ...this.unreadSubject.value };
        Object.keys(currentUnread).forEach(key => {
          if (key.startsWith('group:')) {
            delete currentUnread[key];
          }
        });
        unreadGroups.forEach(item => {
          const key = this.getChatKey(item.group, true);
          currentUnread[key] = 1;
          this.firstUnreadMap[key] = item.first_unread_message?.id || null;
        });
        this.unreadSubject.next(currentUnread);
      },
      error: (err) => console.error('Error fetching unread groups:', err)
    });
  }

  public markAsRead(chatId: number, isGroup: boolean, lastMessageId: number): void {
    if (!this.currentUserId) return;

    const obs = isGroup
      ? this.chatApiService.markGroupMessageAsRead(chatId, lastMessageId)
      : this.chatApiService.markPrivateMessageAsRead(chatId, lastMessageId);

    obs.subscribe({
      next: () => {
        this.clearUnread(chatId, isGroup);
        this.clearFirstUnread(chatId, isGroup);
      },
      error: (err) => console.error(`Error marking messages as read for ${isGroup ? 'group' : 'dm'} ${chatId}:`, err)
    });
  }
}
