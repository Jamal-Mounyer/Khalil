import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError, from, of } from 'rxjs';
import { map, catchError, switchMap } from 'rxjs/operators';
import { AuthService } from './auth.service';
import { Router } from '@angular/router';

export interface Course {
    id?: number;
    title: string;
    description: string;
    slug?: string;
    created_at?: string;
    last_updated_at?: string;
    thumbnail_url?: string;
}

export interface CourseEnrollment {
    course: number;
    progress_percentage: number;
}

export interface CourseElement {
    id?: number;
    course: number;
    title: string;
    type: 'video' | 'audio' | 'document' | 'quiz';
    url: string;
    duration?: string;
    position_index: number;
    brief_description?: string;
    status?: 'not_started' | 'in_progress' | 'finished' | 'skipped';
}

@Injectable({
    providedIn: 'root'
})
export class LearningContentService {
    private apiUrl = 'http://127.0.0.1:8000/api/course';

    constructor(
        private http: HttpClient,
        private authService: AuthService,
        private router: Router
    ) { }

    private getHeaders(): HttpHeaders {
        let headers = new HttpHeaders();
        const token = localStorage.getItem('access_token');
        if (token) {
            headers = headers.set('Authorization', `Bearer ${token}`);
        }
        return headers;
    }

    private handleRequest<T>(requestFn: (headers: HttpHeaders) => Observable<T>): Observable<T> {
        return requestFn(this.getHeaders()).pipe(
            catchError((error: HttpErrorResponse) => {
                if (error.status === 401 && localStorage.getItem('refresh_token')) {
                    // Try to refresh token
                    return this.authService.refreshToken().pipe(
                        switchMap((response: any) => {
                            if (response && response.access) {
                                // Retry the original request with new token
                                return requestFn(this.getHeaders());
                            } else {
                                this.logoutAndRedirect();
                                return throwError(() => new Error('Refresh failed'));
                            }
                        }),
                        catchError((refreshErr) => {
                            this.logoutAndRedirect();
                            return throwError(() => refreshErr);
                        })
                    );
                }
                return throwError(() => error);
            })
        );
    }

    private logoutAndRedirect() {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        this.router.navigate(['/signin']);
    }

    // Course CRUD
    getCourses(): Observable<Course[]> {
        return this.http.get<Course[]>(`${this.apiUrl}/`);
    }

    getCourse(id: number): Observable<Course> {
        return this.http.get<Course>(`${this.apiUrl}/${id}/`);
    }

    createCourse(course: Course, thumbnailImage?: File | null): Observable<Course> {
        const payload = new FormData();
        payload.append('title', course.title);
        payload.append('description', course.description || '');
        if (thumbnailImage) {
            payload.append('thumbnail', thumbnailImage);
        }
        return this.handleRequest(headers => this.http.post<Course>(`${this.apiUrl}/`, payload, { headers }));
    }

    updateCourse(id: number, course: Course, thumbnailImage?: File | null): Observable<Course> {
        const payload = new FormData();
        payload.append('title', course.title);
        payload.append('description', course.description || '');
        if (thumbnailImage) {
            payload.append('thumbnail', thumbnailImage);
        }
        return this.handleRequest(headers => this.http.put<Course>(`${this.apiUrl}/${id}/`, payload, { headers }));
    }

    deleteCourse(id: number): Observable<void> {
        return this.handleRequest(headers => this.http.delete<void>(`${this.apiUrl}/${id}/`, { headers }));
    }

    getCourseElements(courseId: number): Observable<CourseElement[]> {
        return this.http.get<CourseElement[]>(`${this.apiUrl}/element/`).pipe(
            map(elements => elements.filter(el => el.course === courseId))
        );
    }

    getCourseElement(elementId: number): Observable<CourseElement> {
        return this.http.get<CourseElement>(`${this.apiUrl}/element/${elementId}/`);
    }

    getCourseElementProgress(elementId: number): Observable<any> {
        return this.handleRequest(headers => this.http.get<any>(`${this.apiUrl}/element-progress/${elementId}/`, { headers })).pipe(
            catchError(() => of({ status: 'not_started' }))
        );
    }

    updateCourseElementStatus(elementId: number, status: 'not_started' | 'in_progress' | 'finished' | 'skipped'): Observable<any> {
        return this.handleRequest(headers => this.http.put<any>(`${this.apiUrl}/element-progress/${elementId}/`, { status }, { headers }));
    }

    enrollUser(courseId: number): Observable<any> {
        return this.handleRequest(headers => this.http.post(`${this.apiUrl}/${courseId}/enroll/`, {}, { headers }));
    }

    unEnrollUser(courseId: number): Observable<any> {
        return this.handleRequest(headers => this.http.delete(`${this.apiUrl}/${courseId}/unenroll/`, { headers }));
    }

    getMyEnrollments(): Observable<CourseEnrollment[]> {
        return this.handleRequest(headers => this.http.get<CourseEnrollment[]>(`${this.apiUrl}/my-enrollments/`, { headers }));
    }

    saveCourseElement(element: CourseElement, isEdit: boolean): Observable<CourseElement> {
        if (isEdit && element.id) {
            return this.updateCourseElement(element.id, element);
        } else {
            return this.createCourseElement(element);
        }
    }

    createCourseElement(element: CourseElement): Observable<CourseElement> {
        const { id, ...payload } = element;
        payload.duration = (payload.duration && payload.duration.trim() !== '') ? payload.duration : null as any;
        payload.brief_description = (payload.brief_description && payload.brief_description.trim() !== '') ? payload.brief_description : null as any;

        return this.handleRequest(headers => this.http.post<CourseElement>(`${this.apiUrl}/element/`, payload, { headers }));
    }

    updateCourseElement(id: number, element: CourseElement): Observable<CourseElement> {
        const { id: _, ...payload } = element;
        payload.duration = (payload.duration && payload.duration.trim() !== '') ? payload.duration : null as any;
        payload.brief_description = (payload.brief_description && payload.brief_description.trim() !== '') ? payload.brief_description : null as any;

        return this.handleRequest(headers => this.http.put<CourseElement>(`${this.apiUrl}/element/${id}/`, payload, { headers }));
    }

    deleteCourseElement(id: number): Observable<any> {
        return this.handleRequest(headers => this.http.delete(`${this.apiUrl}/element/${id}/`, { headers }));
    }

    // Course Chat Groups
    getCourseChatGroups(courseId?: number): Observable<any[]> {
        let url = `${this.apiUrl}/chat-groups/`;
        if (courseId) {
            url += `?course=${courseId}`;
        }
        return this.handleRequest(headers => this.http.get<any[]>(url, { headers }));
    }

    createCourseChatGroup(courseId: number, groupName?: string): Observable<any> {
        return this.handleRequest(headers => this.http.post(`${this.apiUrl}/chat-groups/`, {
            course: courseId,
            group_name: groupName
        }, { headers }));
    }
}
