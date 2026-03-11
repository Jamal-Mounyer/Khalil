import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { LearningContentService, Course, CourseElement } from '../../services/learning-content.service';

@Component({
  selector: 'app-course-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './course-details.component.html',
  styleUrl: './course-details.component.css'
})
export class CourseDetailsComponent implements OnInit {
  course: Course | null = null;
  elements: CourseElement[] = [];
  isLoading = true;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private learningService: LearningContentService
  ) { }

  ngOnInit(): void {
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
          this.elements = elements.sort((a, b) => (a.position_index || 0) - (b.position_index || 0));
          this.isLoading = false;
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
}
