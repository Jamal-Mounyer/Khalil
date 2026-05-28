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
  private accountApiUrl = 'http://127.0.0.1:8000/api/accounts';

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

  public getGroupAdmins(groupId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/group-chat/${groupId}/admins/`, { headers: this.getHeaders() }).pipe(
      catchError(err => {
        console.error(`Error fetching admins for group ${groupId}:`, err);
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

  public demoteAdmin(groupId: number, userId: number): Observable<any> {
    return this.http.patch<any>(`${this.apiUrl}/group-chat/${groupId}/admins/${userId}/demote/`, {}, { headers: this.getHeaders() });
  }

  public promoteToAdmin(groupId: number, userId: number): Observable<any> {
    return this.http.patch<any>(`${this.apiUrl}/group-chat/${groupId}/admins/${userId}/`, {}, { headers: this.getHeaders() });
  }

  public getCertificationRequests(status?: string): Observable<any[]> {
    let url = `${this.accountApiUrl}/certification/request/`;
    if (status) {
      url += `?status=${status}`;
    }
    return this.http.get<any[]>(url, { headers: this.getHeaders() });
  }

  public reviewCertificationRequest(id: number, status: string, reason: string = '', reviewerUsername?: string): Observable<any> {
    const payload: any = {
      status: status,
      rejection_reason: reason
    };
    if (reviewerUsername) {
      payload.reviewed_by_username = reviewerUsername;
    }
    return this.http.post<any>(`${this.accountApiUrl}/certification/request/${id}/review/`, payload, { headers: this.getHeaders() });
  }

  public downgradeUser(userId: number): Observable<any> {
    return this.http.post<any>(`${this.accountApiUrl}/user/${userId}/downgrade/`, {}, { headers: this.getHeaders() });
  }
}
