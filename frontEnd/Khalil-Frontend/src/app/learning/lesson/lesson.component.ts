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

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private learningService: LearningContentService,
    private sanitizer: DomSanitizer,
    private transloco: TranslocoService,
  ) { }

  ngOnInit(): void {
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
        this.isLoading = false;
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
}

