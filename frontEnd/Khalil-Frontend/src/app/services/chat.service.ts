import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, BehaviorSubject, Subject } from 'rxjs';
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

  private groupSettingsSubject = new Subject<{groupId: number, settings: any}>();
  public groupSettings$ = this.groupSettingsSubject.asObservable();

  private errorsSubject = new Subject<{code: string, message: any}>();
  public errors$ = this.errorsSubject.asObservable();

  private wsUrl = 'ws://127.0.0.1:8000/ws/chat/';

  constructor(
    private http: HttpClient, 
    private authService: AuthService,
    private chatApiService: ChatApiService
  ) { }

  public connect(): void {
    if (this.socket$ && !this.socket$.closed) {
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
      this.groupSettingsSubject.next({
        groupId: message.data.group_id || message.data.group,
        settings: message.data
      });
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
    } 
    else if (message.type === 'error') {
      console.error('Backend Chat Error:', message.error);
      this.errorsSubject.next(message.error);
    }
  }

  public refreshChatLists(): void {
    this.chatApiService.fetchChatList().subscribe(chats => this.chatsSubject.next(chats));
    this.chatApiService.fetchGroupList().subscribe(groups => this.groupsSubject.next(groups));
  }

  public sendMessage(chatId: number, senderId: number, content: string): void {
    if (this.socket$ && !this.socket$.closed) {
      this.socket$.next({
        type: 'chat.private_message.new',
        data: {
          chat_id: Number(chatId),
          sender_id: Number(senderId),
          content: content,
          reply_to_message: null
        }
      });
    } else {
      this.connect();
    }
  }

  public sendGroupMessage(groupId: number, senderId: number, content: string): void {
    if (this.socket$ && !this.socket$.closed) {
      this.socket$.next({
        type: 'chat.group_message.new',
        data: {
          chat_id: Number(groupId),
          sender_id: Number(senderId),
          content: content,
          reply_to_message: null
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

  public disconnect(): void {
    if (this.socket$) {
      this.socket$.complete();
    }
  }
}
