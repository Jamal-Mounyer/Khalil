import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, BehaviorSubject, Subject, EMPTY } from 'rxjs';
import { catchError, filter, map, tap } from 'rxjs/operators';
import { webSocket, WebSocketSubject } from 'rxjs/webSocket';
import { AuthService } from './auth.service';

export interface Chat {
  id: number;
  first_side: number;
  second_side: number;
  created_at: string;
  opposite_user?: any;
  last_message?: string;
}

export interface Message {
  id?: number;
  chat: number;
  sender: number;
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

  private apiUrl = 'http://127.0.0.1:8000/api/chat';
  private wsUrl = 'ws://127.0.0.1:8000/ws/chat/';

  constructor(private http: HttpClient, private authService: AuthService) { }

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
      console.log('Subscribed to rooms:', message.data.rooms);
      this.fetchChatList().subscribe();
      this.fetchGroupList().subscribe();
    } else if (
      message.type === 'chat.private_chat.new_message' ||
      message.type === 'chat.private_message.sent' ||
      message.type === 'chat.group_message.new'
    ) {
      const normalizedMsg: Message = {
        ...message.data,
        chat: message.data.chat || message.data.group,
        sender: Number(message.data.sender)
      };
      console.log('Emitting Message:', normalizedMsg);
      this.messagesSubject.next(normalizedMsg);
    } else if (message.type === 'error') {
      console.error('Backend Chat Error:', message.error);
    } else {
      console.warn('Unhandled message type:', message.type);
    }
  }

  public sendMessage(chatId: number, senderId: number, content: string): void {
    if (this.socket$ && !this.socket$.closed) {
      console.log('WebSocket Sending Message:', { chatId, senderId, content });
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
      console.error('WebSocket is not connected. Cannot send message.');
      this.connect();
    }
  }

  public sendGroupMessage(groupId: number, senderId: number, content: string): void {
    if (this.socket$ && !this.socket$.closed) {
      this.socket$.next({
        type: 'chat.group_message.new',
        data: {
          group_id: Number(groupId),
          sender_id: Number(senderId),
          content: content,
          reply_to_message: null
        }
      });
    }
  }

  public fetchChatList(): Observable<Chat[]> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });

    return this.http.get<Chat[]>(`${this.apiUrl}/private-chat/`, { headers }).pipe(
      tap(chats => this.chatsSubject.next(chats)),
      catchError(err => {
        console.error('Error fetching chats:', err);
        return EMPTY;
      })
    );
  }

  public fetchGroupList(): Observable<GroupChat[]> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });

    return this.http.get<GroupChat[]>(`${this.apiUrl}/group-chat/`, { headers }).pipe(
      tap(groups => this.groupsSubject.next(groups)),
      catchError(err => {
        console.error('Error fetching groups:', err);
        return EMPTY;
      })
    );
  }

  public fetchPrivateMessages(chatId: number): Observable<Message[]> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });

    return this.http.get<Message[]>(`${this.apiUrl}/private-chat/${chatId}/messages/`, { headers }).pipe(
      catchError(err => {
        console.error(`Error fetching messages for chat ${chatId}:`, err);
        return EMPTY;
      })
    );
  }

  public fetchGroupMessages(groupId: number): Observable<Message[]> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });

    return this.http.get<Message[]>(`${this.apiUrl}/group-chat/${groupId}/messages/`, { headers }).pipe(
      catchError(err => {
        console.error(`Error fetching messages for group ${groupId}:`, err);
        return EMPTY;
      })
    );
  }

  public createPrivateChat(secondSideId: number, firstSideId: number): Observable<Chat> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });

    return this.http.post<Chat>(`${this.apiUrl}/private-chat/`, {
      first_side: firstSideId,
      second_side: secondSideId
    }, { headers }).pipe(
      tap(() => this.fetchChatList().subscribe()),
      catchError(err => {
        console.error('Error creating chat:', err);
        throw err;
      })
    );
  }

  public createGroupChat(groupName: string, type: string = 'group'): Observable<GroupChat> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
    return this.http.post<GroupChat>(`${this.apiUrl}/group-chat/`, {
      group_name: groupName,
      type: type
    }, { headers }).pipe(
      tap(() => this.fetchGroupList().subscribe())
    );
  }

  public deleteGroupChat(id: number): Observable<void> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
    return this.http.delete<void>(`${this.apiUrl}/group-chat/${id}/`, { headers }).pipe(
      tap(() => this.fetchGroupList().subscribe())
    );
  }

  public updateGroupChatName(id: number, newName: string): Observable<GroupChat> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
    return this.http.patch<GroupChat>(`${this.apiUrl}/group-chat/${id}/change-name/`, {
      group_name: newName
    }, { headers }).pipe(
      tap(() => this.fetchGroupList().subscribe())
    );
  }

  public getPrivateChatById(id: number): Observable<Chat> {
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
    return this.http.get<Chat>(`${this.apiUrl}/private-chat/${id}/`, { headers });
  }

  public disconnect(): void {
    if (this.socket$) {
      this.socket$.complete();
    }
  }
}
