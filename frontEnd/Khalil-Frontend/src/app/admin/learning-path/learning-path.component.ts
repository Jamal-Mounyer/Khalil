import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Course } from '../../services/learning-content.service';

@Component({
    selector: 'app-learning-path',
    standalone: true,
    imports: [CommonModule],
    templateUrl: './learning-path.component.html',
    styleUrl: './learning-path.component.css'
})
export class LearningPathComponent {
    @Input() courses: Course[] = [];
    @Input() selectedCourse: Course | null = null;
    @Input() isLoading = false;
    @Output() courseDeleted = new EventEmitter<number>();
    @Output() courseEdited = new EventEmitter<Course>();
    @Output() courseSelected = new EventEmitter<Course>();

    onSelect(course: Course) {
        this.courseSelected.emit(course);
    }

    onEdit(course: Course, event: Event) {
        event.stopPropagation();
        this.courseEdited.emit(course);
    }

    onDelete(id: number, event: Event) {
        this.courseDeleted.emit(id);
    }
}
