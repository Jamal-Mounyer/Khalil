import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap } from 'rxjs/operators';

@Injectable({
    providedIn: 'root'
})
export class AuthService {
    private apiUrl = 'http://127.0.0.1:8000';
    private loggedIn = new BehaviorSubject<boolean>(this.hasToken());

    constructor(private http: HttpClient) { }

    private hasToken(): boolean {
        return !!localStorage.getItem('access_token');
    }

    get isLoggedIn$(): Observable<boolean> {
        return this.loggedIn.asObservable();
    }

    get isLoggedIn(): boolean {
        return this.loggedIn.value;
    }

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
                    this.loggedIn.next(true);
                }
            })
        );
    }

    logout(): Observable<any> {
        const refreshToken = localStorage.getItem('refresh_token');
        return this.http.post(`${this.apiUrl}/api/accounts/logout/`, { refresh: refreshToken }).pipe(
            tap(() => {
                localStorage.removeItem('access_token');
                localStorage.removeItem('refresh_token');
                this.loggedIn.next(false);
            })
        );
    }

    forgotPassword(data: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/api/accounts/forgot-password/`, data);
    }

    refreshToken(): Observable<any> {
        const refreshToken = localStorage.getItem('refresh_token');
        return this.http.post<any>(`${this.apiUrl}/api/accounts/token/refresh/`, { refresh: refreshToken }).pipe(
            tap(response => {
                if (response.access) {
                    localStorage.setItem('access_token', response.access);
                }
            })
        );
    }

    private getHeaders(): HttpHeaders {
        let headers = new HttpHeaders();
        const token = localStorage.getItem('access_token');
        if (token) {
            headers = headers.set('Authorization', `Bearer ${token}`);
        }
        return headers;
    }

    getProfile(): Observable<any> {
        return this.http.get(`${this.apiUrl}/api/accounts/my-account/`, { headers: this.getHeaders() });
    }

    updateProfile(data: any): Observable<any> {
        return this.http.patch(`${this.apiUrl}/api/accounts/my-account/`, data, { headers: this.getHeaders() });
    }

    deleteAccount(): Observable<any> {
        return this.http.delete(`${this.apiUrl}/api/accounts/my-account/`, { headers: this.getHeaders() });
    }

    getAllUsers(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/api/accounts/`, { headers: this.getHeaders() });
    }

    getUserById(id: number): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/api/accounts/user/${id}/`, { headers: this.getHeaders() });
    }

    addToContactList(contactUserId: number): Observable<any> {
        return this.http.post(`${this.apiUrl}/api/accounts/contact-list/`, {
            contact_user_id: contactUserId
        }, { headers: this.getHeaders() });
    }

    submitCertificationRequest(cvFile: File): Observable<any> {
        const formData = new FormData();
        formData.append('cv', cvFile);
        return this.http.post(`${this.apiUrl}/api/accounts/certification/request/`, formData, { headers: this.getHeaders() });
    }

    getSettings(): Observable<any> {
        return this.http.get(`${this.apiUrl}/api/accounts/my-account/settings/`, { headers: this.getHeaders() });
    }

    updateSettings(data: any): Observable<any> {
        return this.http.patch(`${this.apiUrl}/api/accounts/my-account/settings/`, data, { headers: this.getHeaders() });
    }

    resetPassword(data: any): Observable<any> {
        return this.http.post(`${this.apiUrl}/api/accounts/reset-password/`, data);
    }

    getBlockList(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/api/accounts/block-list/`, { headers: this.getHeaders() });
    }

    blockUser(blockedUserId: number): Observable<any> {
        return this.http.post(`${this.apiUrl}/api/accounts/block-list/`, { blocked_user_id: blockedUserId }, { headers: this.getHeaders() });
    }

    unblockUser(blockedUserId: number): Observable<any> {
        return this.http.delete(`${this.apiUrl}/api/accounts/block-list/${blockedUserId}/`, { headers: this.getHeaders() });
    }
}

