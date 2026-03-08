import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface Course {
    id?: number;
    title: string;
    description: string;
    url?: string;
    type?: 'video' | 'audio' | 'link';
    slug?: string;
    created_at?: string;
    last_updated_at?: string;
}

export interface CourseElement {
    id?: number;
    course: number;
    title: string;
    type: 'audio' | 'video' | 'quiz' | 'document';
    url: string;
    duration?: string;
    position_index: number;
    brief_description?: string;
}

@Injectable({
    providedIn: 'root'
})
export class LearningContentService {
    private apiUrl = 'http://127.0.0.1:8000/api/courses';

    constructor(private http: HttpClient) { }

    // Course CRUD
    getCourses(): Observable<Course[]> {
        return this.http.get<Course[]>(`${this.apiUrl}/`);
    }

    getCourse(id: number): Observable<Course> {
        return this.http.get<Course>(`${this.apiUrl}/${id}/`);
    }

    createCourse(course: Course): Observable<Course> {
        return this.http.post<Course>(`${this.apiUrl}/`, course);
    }

    updateCourse(id: number, course: Course): Observable<Course> {
        return this.http.put<Course>(`${this.apiUrl}/${id}/`, course);
    }

    deleteCourse(id: number): Observable<any> {
        return this.http.delete(`${this.apiUrl}/${id}/`);
    }

    getCourseElements(courseId: number): Observable<CourseElement[]> {
        return this.http.get<CourseElement[]>(`${this.apiUrl}/${courseId}/elements/`);
    }

    createCourseElement(element: CourseElement): Observable<CourseElement> {
        return this.http.post<CourseElement>(`${this.apiUrl}/elements/`, element);
    }

    updateCourseElement(id: number, element: CourseElement): Observable<CourseElement> {
        return this.http.put<CourseElement>(`${this.apiUrl}/elements/${id}/`, element);
    }

    deleteCourseElement(id: number): Observable<any> {
        return this.http.delete(`${this.apiUrl}/elements/${id}/`);
    }
}
