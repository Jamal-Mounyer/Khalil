import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { LearningContentService, Course, CourseElement } from '../../services/learning-content.service';
import { LearningPathComponent } from '../learning-path/learning-path.component';
import { NewLearningPathComponent } from '../new-learning-path/new-learning-path.component';

import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-manage-learning-content',
  standalone: true,
  imports: [CommonModule, FormsModule, LearningPathComponent, NewLearningPathComponent, ConfirmModalComponent],
  templateUrl: './manage-learning-content.component.html',
  styleUrl: './manage-learning-content.component.css'
})
export class ManageLearningContentComponent implements OnInit {
  draggedElementIndex: number | null = null;
  dragOverIndex: number | null = null;
  courses: Course[] = [];
  selectedCourse: Course | null = null;
  elements: CourseElement[] = [];
  isLoading = false;
  showCourseModal = false;
  showElementModal = false;
  isEditingCourse = false;
  isEditingElement = false;
  currentCourseId?: number;
  currentElementId?: number;
  courseForm: Course = { title: '', description: '', thumbnail_url: '' };
  elementForm: CourseElement = { course: 0, title: '', type: 'video', url: '', position_index: 0, brief_description: '', duration: '' };
  elementErrors: any = {};
  courseErrors: any = {};

  confirmModalState = {
    show: false,
    title: '',
    message: '',
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    confirmAction: null as (() => void) | null
  };

  constructor(private learningService: LearningContentService) { }

  ngOnInit(): void {
    this.loadCourses();
  }

  loadCourses() {
    this.isLoading = true;
    this.learningService.getCourses().subscribe({
      next: (data) => {
        this.courses = data;
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error loading courses:', err);
        this.isLoading = false;
      }
    });
  }

  selectCourse(course: Course): void {
    this.selectedCourse = course;
    if (course.id) {
      this.loadElements(course.id);
    }
  }

  loadElements(courseId: number): void {
    this.learningService.getCourseElements(courseId).subscribe({
      next: (data) => {
        this.elements = data;
      },
      error: (err) => {
        console.error('Error loading elements', err);
      }
    });
  }

  // Course Actions
  openNewCourseModal() {
    this.isEditingCourse = false;
    this.currentCourseId = undefined;
    this.courseForm = { title: '', description: '', thumbnail_url: '' };
    this.showCourseModal = true;
  }

  openEditCourseModal(course: Course) {
    this.isEditingCourse = true;
    this.currentCourseId = course.id;
    this.courseForm = { ...course };
    this.showCourseModal = true;
  }

  closeCourseModal() {
    this.showCourseModal = false;
    this.isEditingCourse = false;
    this.currentCourseId = undefined;
    this.courseErrors = {};
  }

  saveCourse(payload: { course: Course; thumbnail_image?: File | null }) {
    const course = payload?.course || this.courseForm;
    const thumbnailImage = payload?.thumbnail_image;
    this.courseErrors = {};

    if (course.title && course.description) {
      if (this.isEditingCourse && this.currentCourseId) {
        this.learningService.updateCourse(this.currentCourseId, course, thumbnailImage).subscribe({
          next: () => {
            this.loadCourses();
            this.closeCourseModal();
          },
          error: (err) => {
            console.error('Error updating course:', err);
            if (err.error) this.courseErrors = err.error;
          }
        });
      } else {
        this.learningService.createCourse(course, thumbnailImage).subscribe({
          next: () => {
            this.loadCourses();
            this.showCourseModal = false;
            this.courseErrors = {};
          },
          error: (err) => {
            console.error('Error saving course:', err);
            if (err.error) this.courseErrors = err.error;
          }
        });
      }
    } else {
      if (!course.title) this.courseErrors.title = ['Title is required'];
      if (!course.description) this.courseErrors.description = ['Description is required'];
    }
  }

  openConfirmModal(title: string, message: string, confirmText: string, cancelText: string, action: () => void): void {
    this.confirmModalState = {
      show: true,
      title,
      message,
      confirmText,
      cancelText,
      confirmAction: action
    };
  }

  closeConfirmModal(): void {
    this.confirmModalState.show = false;
    this.confirmModalState.confirmAction = null;
  }

  onConfirmModalSubmit(): void {
    if (this.confirmModalState.confirmAction) {
      this.confirmModalState.confirmAction();
    }
    this.closeConfirmModal();
  }

  deleteCourse(id: number): void {
    this.openConfirmModal(
      'Delete Course',
      'Are you sure you want to delete this course?',
      'Delete',
      'Cancel',
      () => {
        this.learningService.deleteCourse(id).subscribe(() => this.loadCourses());
      }
    );
  }

  // Element Actions
  openAddElementModal(): void {
    if (!this.selectedCourse) return;
    this.isEditingElement = false;
    this.currentElementId = undefined;

    const maxIndex = this.elements.reduce((max, el) => Math.max(max, el.position_index), 0);

    this.elementForm = {
      course: this.selectedCourse.id!,
      title: '',
      type: 'video',
      url: '',
      position_index: maxIndex + 1,
      brief_description: '',
      duration: ''
    };
    this.showElementModal = true;
  }

  openEditElementModal(element: CourseElement) {
    this.isEditingElement = true;
    this.currentElementId = element.id;
    this.elementForm = { ...element };
    this.showElementModal = true;
  }

  closeElementModal() {
    this.showElementModal = false;
    this.isEditingElement = false;
    this.currentElementId = undefined;
    this.elementErrors = {};
    this.elementForm = {
      course: 0,
      title: '',
      type: 'video',
      url: '',
      position_index: 0,
      brief_description: '',
      duration: ''
    };
  }

  saveElement(): void {
    this.elementErrors = {};
    const titleVal = this.elementForm.title?.trim();
    const urlVal = this.elementForm.url?.trim();

    if (titleVal && urlVal) {
      let url = urlVal;
      if (url && !url.startsWith('http')) {
        url = 'https://' + url;
      }
      this.elementForm.url = url;

      if (this.elementForm.duration) {
        this.elementForm.duration = this.formatDuration(this.elementForm.duration);
      }
      this.elementForm.course = this.selectedCourse!.id!;

      this.learningService.saveCourseElement(this.elementForm, this.isEditingElement).subscribe({
        next: (res: any) => {
          if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
          this.showElementModal = false;
        },
        error: (err: any) => {
          console.error('Error saving element payload:', this.elementForm);
          if (err.error) {
            this.elementErrors = err.error;
          }
        }
      });
    } else {
      if (!titleVal) this.elementErrors.title = ['Title is required'];
      if (!urlVal) this.elementErrors.url = ['Source URL is required'];
    }
  }

  deleteElement(id: number): void {
    this.openConfirmModal(
      'Delete Lesson',
      'Are you sure you want to delete this lesson?',
      'Delete',
      'Cancel',
      () => {
        this.learningService.deleteCourseElement(id).subscribe(() => {
          if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
        });
      }
    );
  }

  updateElementPosition(element: CourseElement, newPositionStr: string): void {
    const newPosition = parseInt(newPositionStr, 10);
    if (isNaN(newPosition) || newPosition < 0 || element.position_index === newPosition) {
      if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
      return;
    }

    const updatedElement = { ...element, position_index: newPosition };
    this.learningService.saveCourseElement(updatedElement, true).subscribe({
      next: () => {
        if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
      },
      error: (err) => {
        console.error('Failed to update element position', err);
        if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
        alert('Failed to update the lesson position.');
      }
    });
  }

  // Drag and Drop Handlers
  onDragStart(index: number): void {
    this.draggedElementIndex = index;
  }

  onDragOver(event: DragEvent, index: number): void {
    event.preventDefault();
    this.dragOverIndex = index;
  }

  onDrop(event: DragEvent, dropIndex: number): void {
    event.preventDefault();
    if (this.draggedElementIndex === null || this.draggedElementIndex === dropIndex) {
      this.draggedElementIndex = null;
      this.dragOverIndex = null;
      return;
    }

    // Reorder the local array
    const movedItem = this.elements.splice(this.draggedElementIndex, 1)[0];
    this.elements.splice(dropIndex, 0, movedItem);

    // Update position_index for all items based on their new array index
    this.elements.forEach((el, idx) => {
      el.position_index = idx + 1;
    });

    // Save all changes to backend
    this.saveAllElementPositions();

    this.draggedElementIndex = null;
    this.dragOverIndex = null;
  }

  onDragEnd(): void {
    this.draggedElementIndex = null;
    this.dragOverIndex = null;
  }

  private async saveAllElementPositions(): Promise<void> {
    const elementsToUpdate = [...this.elements];

    try {
      //Stage 1: Temporary high-offset to clear lower indices and avoid conflicts
      for (let i = 0; i < elementsToUpdate.length; i++) {
        const tempEl = { ...elementsToUpdate[i], position_index: 300 + i };
        //use a promise-based approach to ensure sequential execution
        await firstValueFrom(this.learningService.saveCourseElement(tempEl, true));
      }

      //Stage 2: Assign final correct positions
      for (let i = 0; i < elementsToUpdate.length; i++) {
        const finalEl = { ...elementsToUpdate[i], position_index: i + 1 };
        await firstValueFrom(this.learningService.saveCourseElement(finalEl, true));
      }

      console.log('Successfully reordered all elements');
    } catch (err) {
      console.error('Error during bulk position update:', err);
      alert('Failed to save the new order. Please refresh and try again.');
    }
  }

  private formatDuration(val: string): string {
    const parts = val.split(':').map(p => p.trim());
    if (parts.length === 1) {
      return `00:${parts[0].padStart(2, '0')}:00`;
    } else if (parts.length === 2) {
      return `00:${parts[0].padStart(2, '0')}:${parts[1].padStart(2, '0')}`;
    } else if (parts.length === 3) {
      return `${parts[0].padStart(2, '0')}:${parts[1].padStart(2, '0')}:${parts[2].padStart(2, '0')}`;
    }
    return val;
  }

  private formatSeconds(seconds: number): string {
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = seconds % 60;
    if (h > 0) {
      return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    }
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  }
}
