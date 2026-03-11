import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';

export interface Course {
    id?: number;
    title: string;
    description: string;
    slug?: string;
    created_at?: string;
    last_updated_at?: string;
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
}

@Injectable({
    providedIn: 'root'
})
export class LearningContentService {
    private apiUrl = 'http://127.0.0.1:8000/api/course';

    constructor(private http: HttpClient) { }

    // Course CRUD
    getCourses(): Observable<Course[]> {
        return this.http.get<Course[]>(`${this.apiUrl}/`);
    }

    getCourse(id: number): Observable<Course> {
        return this.http.get<Course>(`${this.apiUrl}/${id}/`);
    }

    createCourse(course: Course): Observable<Course> {
        const payload = { title: course.title, description: course.description };
        return this.http.post<Course>(`${this.apiUrl}/`, payload);
    }

    updateCourse(id: number, course: Course): Observable<Course> {
        const payload = { title: course.title, description: course.description };
        return this.http.put<Course>(`${this.apiUrl}/${id}/`, payload);
    }

    deleteCourse(id: number): Observable<void> {
        return this.http.delete<void>(`${this.apiUrl}/${id}/`);
    }

    getCourseElements(courseId: number): Observable<CourseElement[]> {
        return this.http.get<CourseElement[]>(`${this.apiUrl}/element/`).pipe(
            map(elements => elements.filter(el => el.course === courseId))
        );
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

        return this.http.post<CourseElement>(`${this.apiUrl}/element/`, payload);
    }

    updateCourseElement(id: number, element: CourseElement): Observable<CourseElement> {
        const { id: _, ...payload } = element;
        payload.duration = (payload.duration && payload.duration.trim() !== '') ? payload.duration : null as any;
        payload.brief_description = (payload.brief_description && payload.brief_description.trim() !== '') ? payload.brief_description : null as any;

        return this.http.put<CourseElement>(`${this.apiUrl}/element/${id}/`, payload);
    }

    deleteCourseElement(id: number): Observable<any> {
        return this.http.delete(`${this.apiUrl}/element/${id}/`);
    }
}
