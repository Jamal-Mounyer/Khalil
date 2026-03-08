import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { LearningContentService, Course, CourseElement } from '../../services/learning-content.service';
import { LearningPathComponent } from '../learning-path/learning-path.component';
import { NewLearningPathComponent } from '../new-learning-path/new-learning-path.component';

@Component({
  selector: 'app-manage-learning-content',
  standalone: true,
  imports: [CommonModule, FormsModule, LearningPathComponent, NewLearningPathComponent],
  templateUrl: './manage-learning-content.component.html',
  styleUrl: './manage-learning-content.component.css'
})
export class ManageLearningContentComponent implements OnInit {
  courses: Course[] = [];
  selectedCourse: Course | null = null;
  elements: CourseElement[] = [];
  isEditingCourse = false;
  showCourseModal = false;
  courseForm: Course = { title: '', description: '' };

  isEditingElement = false;
  elementForm: CourseElement = { course: 0, title: '', type: 'video', url: '', position_index: 0 };

  constructor(private learningService: LearningContentService) { }

  ngOnInit(): void {
    this.loadCourses();
  }

  loadCourses(): void {
    const fakeCourses: Course[] = [
      { id: 1, title: 'Introduction to Islam', description: 'Learn the basics of the Islamic religion, from the fundamentals to the practices.' },
      { id: 2, title: 'Islamic History 101', description: 'Explore the rich history of Islamic civilization and its global impact.' },
      { id: 3, title: 'Quran Recitation (Tajweed)', description: 'Master the rules of Tajweed for beautiful and correct recitation.' }
    ];

    this.learningService.getCourses().subscribe({
      next: (data) => {
        this.courses = data.length > 0 ? data : fakeCourses;
      },
      error: () => {
        this.courses = fakeCourses;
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
    const fakeElements: { [key: number]: CourseElement[] } = {
      1: [
        { id: 101, course: 1, title: 'The Islamic History', type: 'video', url: 'https://www.youtube.com/watch?v=alphabet', position_index: 0 },
        { id: 102, course: 1, title: 'Basic Islamic Teachings', type: 'video', url: 'https://www.youtube.com/watch?v=greetings', position_index: 1 }
      ],
      2: [
        { id: 201, course: 2, title: 'The Golden Age for Islam', type: 'video', url: 'https://www.youtube.com/watch?v=goldenage', position_index: 0 }
      ],
      3: [
        { id: 301, course: 3, title: 'Rules of Nun Sakinah', type: 'video', url: 'https://www.youtube.com/watch?v=tajweed1', position_index: 0 }
      ]
    };

    this.learningService.getCourseElements(courseId).subscribe({
      next: (data) => {
        this.elements = data.length > 0 ? data : (fakeElements[courseId] || []);
      },
      error: () => {
        this.elements = fakeElements[courseId] || [];
      }
    });
  }

  // Course Actions
  openCourseForm(course?: Course): void {
    if (course) {
      this.courseForm = { ...course };
      this.isEditingCourse = true;
    } else {
      this.courseForm = { title: '', description: '' };
      this.isEditingCourse = false;
    }
    this.showCourseModal = true;
  }

  onCourseSave(course: Course): void {
    if (this.isEditingCourse && course.id) {
      this.learningService.updateCourse(course.id, course).subscribe(() => {
        this.loadCourses();
        this.showCourseModal = false;
      });
    } else {
      this.learningService.createCourse(course).subscribe(() => {
        this.loadCourses();
        this.showCourseModal = false;
      });
    }
  }

  deleteCourse(id: number): void {
    if (confirm('Are you sure you want to delete this course?')) {
      this.learningService.deleteCourse(id).subscribe(() => this.loadCourses());
    }
  }

  // Element Actions
  openElementForm(element?: CourseElement): void {
    if (element) {
      this.elementForm = { ...element };
      this.isEditingElement = true;
    } else if (this.selectedCourse?.id) {
      this.elementForm = {
        course: this.selectedCourse.id,
        title: '',
        type: 'video',
        url: '',
        position_index: this.elements.length
      };
      this.isEditingElement = false;
    }
  }

  saveElement(): void {
    if (this.isEditingElement && this.elementForm.id) {
      this.learningService.updateCourseElement(this.elementForm.id, this.elementForm).subscribe(() => {
        if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
        this.isEditingElement = false;
      });
    } else {
      this.learningService.createCourseElement(this.elementForm).subscribe(() => {
        if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
      });
    }
  }

  deleteElement(id: number): void {
    if (confirm('Delete this element?')) {
      this.learningService.deleteCourseElement(id).subscribe(() => {
        if (this.selectedCourse?.id) this.loadElements(this.selectedCourse.id);
      });
    }
  }
}
