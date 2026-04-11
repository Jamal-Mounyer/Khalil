import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class ChatbotService {
  private apiUrl = 'http://127.0.0.1:8000/api/chatbot/chat/';

  constructor(private http: HttpClient) {}

  private getHeaders(): HttpHeaders {
    return new HttpHeaders().set('Authorization', `Bearer ${localStorage.getItem('access_token')}`);
  }

  getSessions(): Observable<any[]> {
    return this.http.get<any[]>(this.apiUrl, { headers: this.getHeaders() });
  }

  createSession(): Observable<any> {
    return this.http.post<any>(this.apiUrl, {}, { headers: this.getHeaders() });
  }

  getHistory(sessionId: number): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}${sessionId}/prompts/`, { headers: this.getHeaders() });
  }

  sendPrompt(sessionId: number, prompt: string): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}${sessionId}/prompts/`, { prompt }, { headers: this.getHeaders() });
  }
}
