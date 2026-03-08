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
    @Output() courseSelected = new EventEmitter<Course>();
    @Output() courseEdited = new EventEmitter<Course>();
    @Output() courseDeleted = new EventEmitter<number>();

    onSelect(course: Course) {
        this.courseSelected.emit(course);
    }

    onEdit(course: Course) {
        this.courseEdited.emit(course);
    }

    onDelete(id: number) {
        this.courseDeleted.emit(id);
    }
}
