import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { LearningContentService, CourseElement } from '../../services/learning-content.service';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';

@Component({
  selector: 'app-lesson',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './lesson.component.html',
  styleUrl: './lesson.component.css'
})
export class LessonComponent implements OnInit {
  element: CourseElement | null = null;
  isLoading = true;
  safeUrl: SafeResourceUrl | null = null;
  statusOptions: Array<{ value: 'not_started' | 'in_progress' | 'finished' | 'skipped'; labelKey: string }> = [];

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private learningService: LearningContentService,
    private sanitizer: DomSanitizer,
    private transloco: TranslocoService,
  ) { }

  ngOnInit(): void {
    this.statusOptions = [
      { value: 'not_started', labelKey: 'learning.status.notStarted' },
      { value: 'in_progress', labelKey: 'learning.status.inProgress' },
      { value: 'finished', labelKey: 'learning.status.finished' },
      { value: 'skipped', labelKey: 'learning.status.skipped' }
    ];

    const elementId = Number(this.route.snapshot.paramMap.get('id'));
    if (elementId) {
      this.loadLesson(elementId);
    } else {
      this.goBack();
    }
  }

  loadLesson(elementId: number): void {
    this.learningService.getCourseElement(elementId).subscribe({
      next: (elem) => {
        this.element = elem;
        this.safeUrl = this.getEmbedUrl(elem.url);

        this.learningService.getCourseElementProgress(elementId).subscribe({
          next: (progress) => {
            if (this.element && progress) {
              this.element.status = progress.status;
              if (!this.element.status || this.element.status === 'not_started') {
                this.changeLessonStatus(this.element, 'in_progress');
              }
            }
            this.isLoading = false;
          },
          error: (err) => {
            console.error('Error loading lesson progress', err);
            this.isLoading = false;
          }
        });
      },
      error: (err) => {
        console.error('Error loading lesson details', err);
        this.isLoading = false;
        this.goBack();
      }
    });
  }

  getEmbedUrl(url: string | undefined): SafeResourceUrl | null {
    if (!url) return null;
    let finalUrl = url;

    const regExp = /^.*(youtu.be\/|v\/|u\/\w\/|embed\/|watch\?v=|\&v=)([^#\&\?]*).*/;
    const match = url.match(regExp);

    if (match && match[2].length === 11) {
      finalUrl = 'https://www.youtube.com/embed/' + match[2];
    }

    return this.sanitizer.bypassSecurityTrustResourceUrl(finalUrl);
  }

  isYouTube(url: string | undefined): boolean {
    if (!url) return false;
    return url.includes('youtube.com') || url.includes('youtu.be');
  }

  goBack(): void {
    if (this.element && this.element.course) {
      this.router.navigate(['/learning/course-details', this.element.course]);
    } else {
      this.router.navigate(['/learning/courses']);
    }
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

  changeLessonStatus(element: CourseElement, value: 'not_started' | 'in_progress' | 'finished' | 'skipped'): void {
    if (!element.id || element.status === value) {
      return;
    }

    this.learningService.updateCourseElementStatus(element.id, value).subscribe({
      next: () => {
        element.status = value;
      },
      error: (err) => {
        console.error('Failed to update lesson status', err);
      }
    });
  }
}
