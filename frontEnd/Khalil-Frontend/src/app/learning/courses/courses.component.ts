import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { LearningContentService, Course } from '../../services/learning-content.service';
import { FooterComponent } from "../../shared/footer/footer.component";

@Component({
  selector: 'app-courses',
  standalone: true,
  imports: [CommonModule, FooterComponent],
  templateUrl: './courses.component.html',
  styleUrl: './courses.component.css'
})
export class CoursesComponent implements OnInit {
  courses: Course[] = [];
  isLoading = true;

  constructor(
    private learningService: LearningContentService,
    private router: Router
  ) { }

  ngOnInit(): void {
    this.loadCourses();
  }

  loadCourses(): void {
    this.learningService.getCourses().subscribe({
      next: (data) => {
        this.courses = data;
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error loading courses', err);
        this.isLoading = false;
      }
    });
  }

  viewDetails(courseId: number): void {
    this.router.navigate(['/learning/course-details', courseId]);
  }
}
