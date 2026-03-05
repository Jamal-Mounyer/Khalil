import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';

@Injectable({
    providedIn: 'root'
})
export class AuthService {
    private apiUrl = 'http://127.0.0.1:8000';

    constructor(private http: HttpClient) { }

    signUp(userData: any): Observable<any> {
        const mappedData = {
            email: userData.email,
            username: userData.username,
            password: userData.password,
            first_name: userData.firstName,
            mid_name: userData.middleName,
            last_name: userData.lastName,
            gender: userData.gender === 'male' ? 'm' : (userData.gender === 'female' ? 'f' : userData.gender),
            dob: userData.dob,
            phone_number: userData.phone
        };
        return this.http.post(`${this.apiUrl}/api/accounts/register/`, mappedData);
    }

    signIn(credentials: any): Observable<any> {
        return this.http.post<any>(`${this.apiUrl}/api/accounts/token/`, credentials).pipe(
            tap(response => {
                if (response.access) {
                    localStorage.setItem('access_token', response.access);
                    localStorage.setItem('refresh_token', response.refresh);
                }
            })
        );
    }

    forgotPassword(data: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/forgot-password`, data);
    }
}

