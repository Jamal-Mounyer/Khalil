import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';

@Component({
  selector: 'app-course-progress',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './course-progress.component.html',
  styleUrl: './course-progress.component.css',
})
export class CourseProgressComponent {}
