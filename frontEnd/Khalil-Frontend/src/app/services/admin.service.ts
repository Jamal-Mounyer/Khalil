import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, EMPTY } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { GroupChat } from './chat.service';

@Injectable({
  providedIn: 'root'
})
export class AdminService {
  private apiUrl = 'http://127.0.0.1:8000/api/chat';

  constructor(private http: HttpClient) { }

  private getHeaders(): HttpHeaders {
    return new HttpHeaders({
      'Authorization': `Bearer ${localStorage.getItem('access_token')}`
    });
  }

  public getGroupMembers(groupId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/${groupId}/members/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error(`Error fetching members for group ${groupId}:`, err);
        return EMPTY;
      })
    );
  }

  public getGroupSettings(groupId: number): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/group-chat/${groupId}/settings/`, { headers: this.getHeaders() });
  }

  public updateGroupSettings(groupId: number, settings: any): Observable<any> {
    return this.http.patch<any>(`${this.apiUrl}/group-chat/${groupId}/settings/`, settings, { headers: this.getHeaders() });
  }

  public createGroupChat(groupName: string, type: string = 'group'): Observable<GroupChat> {
    return this.http.post<GroupChat>(`${this.apiUrl}/group-chat/`, {
      group_name: groupName,
      type: type
    }, { headers: this.getHeaders() });
  }

  public deleteGroupChat(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/group-chat/${id}/`, { headers: this.getHeaders() });
  }

  public updateGroupChatName(id: number, newName: string): Observable<GroupChat> {
    return this.http.patch<GroupChat>(`${this.apiUrl}/group-chat/${id}/change-name/`, {
      group_name: newName
    }, { headers: this.getHeaders() });
  }
}
