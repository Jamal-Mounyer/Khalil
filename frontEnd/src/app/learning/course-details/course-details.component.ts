import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { LearningContentService, Course, CourseElement } from '../../services/learning-content.service';
import { forkJoin } from 'rxjs';

@Component({
  selector: 'app-course-details',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './course-details.component.html',
  styleUrl: './course-details.component.css'
})
export class CourseDetailsComponent implements OnInit {
  course: Course | null = null;
  elements: CourseElement[] = [];
  isLoading = true;

  statusOptions: Array<{ value: 'not_started' | 'in_progress' | 'finished' | 'skipped'; label: string }> = [];

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private learningService: LearningContentService,
    private transloco: TranslocoService,
  ) { }

  ngOnInit(): void {
    this.statusOptions = [
      { value: 'not_started', label: this.transloco.translate('learning.status.notStarted') || 'Not started' },
      { value: 'in_progress', label: this.transloco.translate('learning.status.inProgress') || 'In progress' },
      { value: 'finished', label: this.transloco.translate('learning.status.finished') || 'Finished' },
      { value: 'skipped', label: this.transloco.translate('learning.status.skipped') || 'Skipped' }
    ];

    const courseId = Number(this.route.snapshot.paramMap.get('id'));
    if (courseId) {
      this.loadData(courseId);
    } else {
      this.router.navigate(['/learning/courses']);
    }
  }

  loadData(courseId: number): void {
    this.isLoading = true;

    this.learningService.getCourses().subscribe(courses => {
      this.course = courses.find(c => c.id === courseId) || null;
      if (!this.course) {
        this.router.navigate(['/learning/courses']);
        return;
      }
      this.learningService.getCourseElements(courseId).subscribe({
        next: (elements) => {
          const sortedElements = elements.sort((a, b) => (a.position_index || 0) - (b.position_index || 0));
          if (sortedElements.length === 0) {
            this.elements = [];
            this.isLoading = false;
            return;
          }

          const progressRequests = sortedElements.map(el => this.learningService.getCourseElementProgress(el.id!));
          forkJoin(progressRequests).subscribe({
            next: (progresses: any[]) => {
              this.elements = sortedElements.map((el, idx) => {
                return {
                  ...el,
                  status: progresses[idx]?.status || 'not_started'
                };
              });
              this.isLoading = false;
            },
            error: (err) => {
              console.error('Error fetching progress elements:', err);
              this.elements = sortedElements;
              this.isLoading = false;
            }
          });
        },
        error: (err) => {
          console.error('Error loading elements', err);
          this.isLoading = false;
        }
      });
    });
  }

  startLesson(elementId: number): void {
    this.router.navigate(['/learning/lesson', elementId]);
  }

  elementTypeLabel(type: string | undefined): string {
    if (!type) return '';
    const norm = type.toLowerCase();
    const keys: Record<string, string> = {
      video: 'learning.typeVideo',
      audio: 'learning.typeAudio',
      document: 'learning.typeDocument',
      quiz: 'learning.typeQuiz',
    };
    const tk = keys[norm];
    return tk ? this.transloco.translate(tk) : type;
  }

  lessonStatusLabel(status: string | undefined): string {
    if (!status) {
      return this.transloco.translate('learning.status.notStarted') || 'Not started';
    }
    const labels: Record<string, string> = {
      not_started: this.transloco.translate('learning.status.notStarted') || 'Not started',
      in_progress: this.transloco.translate('learning.status.inProgress') || 'In progress',
      finished: this.transloco.translate('learning.status.finished') || 'Finished',
      skipped: this.transloco.translate('learning.status.skipped') || 'Skipped',
    };
    return labels[status] || status;
  }

  changeLessonStatus(event: Event, element: CourseElement): void {
    event.stopPropagation();
    const selectedValue = (event.target as HTMLSelectElement)?.value as 'not_started' | 'in_progress' | 'finished' | 'skipped';
    if (!selectedValue || element.status === selectedValue) {
      return;
    }

    this.learningService.updateCourseElementStatus(element.id!, selectedValue).subscribe({
      next: () => {
        element.status = selectedValue;
      },
      error: (err) => {
        console.error('Failed to update lesson status', err);
      }
    });
  }
}
