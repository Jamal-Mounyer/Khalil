import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
    providedIn: 'root'
})
export class AuthService {
    private apiUrl = 'http://127.0.0.1:8000';

    constructor(private http: HttpClient) { }

    signUp(userData: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/sign-up`, userData);
    }

    signIn(credentials: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/sign-in`, credentials);
    }

    forgotPassword(data: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/forgot-password`, data);
    }
}

