import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService } from './auth.service';

@Injectable({
  providedIn: 'root'
})
export class ChatbotService {
  private apiUrl = 'http://127.0.0.1:8000/api/chatbot/ask/';

  constructor(private http: HttpClient, private authService: AuthService) {}

  sendMessage(content: string, sessionId: string): Observable<any> {
    const headers = new HttpHeaders().set('Authorization', `Bearer ${localStorage.getItem('access_token')}`);
    
    const body = {
      message: content,
      session_id: sessionId
    };

    return this.http.post<any>(this.apiUrl, body, { headers });
  }
}
