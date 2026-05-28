import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, EMPTY, of } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { Chat, GroupChat, Message } from './chat.service';

@Injectable({
  providedIn: 'root'
})
export class ChatApiService {
  private baseUrl = 'http://127.0.0.1:8000';
  private apiUrl = `${this.baseUrl}/api/chat`;

  constructor(private http: HttpClient) { }

  private getHeaders(): HttpHeaders {
    return new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
  }

  public fetchChatList(): Observable<Chat[]> {
    return this.http.get<Chat[]>(`${this.apiUrl}/private-chat/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error('Error fetching chats:', err);
        return EMPTY;
      })
    );
  }

  public fetchGroupList(): Observable<GroupChat[]> {
    return this.http.get<GroupChat[]>(`${this.apiUrl}/group-chat/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error('Error fetching groups:', err);
        return EMPTY;
      })
    );
  }

  public fetchPrivateMessages(chatId: number): Observable<Message[]> {
    return this.http.get<Message[]>(`${this.apiUrl}/private-chat/${chatId}/messages/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error(`Error fetching messages for chat ${chatId}:`, err);
        return EMPTY;
      })
    );
  }

  public fetchGroupMessages(groupId: number): Observable<Message[]> {
    return this.http.get<Message[]>(`${this.apiUrl}/group-chat/${groupId}/messages/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error(`Error fetching messages for group ${groupId}:`, err);
        return EMPTY;
      })
    );
  }

  public createPrivateChat(recipientId: number): Observable<any> {
    return this.http.post<any>(`http://127.0.0.1:8000/api/accounts/contact-list/`, {
      contact_user_id: recipientId
    }, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error('Error creating chat:', err);
        throw err;
      })
    );
  }

  public joinGroup(groupId: number): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/group-chat/${groupId}/join/`, {}, { headers: this.getHeaders() });
  }

  public leaveGroup(groupId: number): Observable<any> {
    return this.http.delete<any>(`${this.apiUrl}/group-chat/${groupId}/quit/`, { headers: this.getHeaders() });
  }

  public createGroup(groupName: string): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/group-chat/`, { group_name: groupName, type: 'group' }, { headers: this.getHeaders() });
  }

  public getPrivateChatById(id: number): Observable<Chat> {
    return this.http.get<Chat>(`${this.apiUrl}/private-chat/${id}/`, { headers: this.getHeaders() });
  }

  public searchUsers(username: string): Observable<any[]> {
    return this.http.get<any[]>(`${this.baseUrl}/api/accounts/search/`, {
      params: { username },
      headers: this.getHeaders()
    });
  }

  public searchGroups(group_name: string): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/search/`, {
      params: { group_name },
      headers: this.getHeaders()
    });
  }

  public fetchGroupMembers(groupId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/${groupId}/members/`, { headers: this.getHeaders() });
  }

  public blockGroupMember(groupId: number, userId: number): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/group-chat/${groupId}/members/${userId}/block/`, {}, { headers: this.getHeaders() });
  }

  public unblockGroupMember(groupId: number, userId: number): Observable<any> {
    return this.http.delete<any>(`${this.apiUrl}/group-chat/${groupId}/blocked-members/${userId}/`, { headers: this.getHeaders() });
  }

  public fetchBlockedMembers(groupId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/${groupId}/blocked-members/`, { headers: this.getHeaders() });
  }

  public fetchPrivateUnreadMessages(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/private-chat/unread-messages/`, { headers: this.getHeaders() });
  }

  public fetchGroupUnreadMessages(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/unread-messages/`, { headers: this.getHeaders() });
  }

  public markPrivateMessageAsRead(chatId: number, messageId: number): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/private-chat/${chatId}/mark-read/`, { message_id: messageId }, { headers: this.getHeaders() });
  }

  public markGroupMessageAsRead(groupId: number, messageId: number): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/group-chat/${groupId}/mark-read/`, { message_id: messageId }, { headers: this.getHeaders() });
  }

  public getGroupSettings(groupId: number): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/group-chat/${groupId}/settings/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error(`Error fetching settings for group ${groupId}:`, err);
        return of(null);
      })
    );
  }
}
