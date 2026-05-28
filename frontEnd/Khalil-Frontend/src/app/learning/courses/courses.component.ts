import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { LearningContentService, Course } from '../../services/learning-content.service';
import { FooterComponent } from "../../shared/footer/footer.component";
import { CourseTabsComponent } from '../course-tabs/course-tabs.component';
import { CourseCardComponent } from '../course-card/course-card.component';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-courses',
  standalone: true,
  imports: [
    CommonModule,
    FooterComponent,
    CourseTabsComponent,
    CourseCardComponent,
    ConfirmModalComponent,
    ToastNotificationComponent,
    TranslocoModule,
  ],
  templateUrl: './courses.component.html',
  styleUrl: './courses.component.css'
})
export class CoursesComponent implements OnInit {
  allCourses: Course[] = [];
  displayedCourses: Course[] = [];
  enrolledCourseIds: Set<number> = new Set();
  enrolledCourseProgress: Record<number, number> = {};
  isLoading = true;
  activeTab: 'enrolled' | 'explore' = 'explore';

  constructor(
    private learningService: LearningContentService,
    private router: Router,
    private authService: AuthService,
    private transloco: TranslocoService,
  ) { }

  ngOnInit(): void {
    this.loadCoursesAndEnrollments();
  }

  loadCoursesAndEnrollments(): void {
    this.isLoading = true;

    this.learningService.getMyEnrollments().subscribe({
      next: (enrollments) => {
        console.log('Enrollments loaded:', enrollments);
        this.enrolledCourseIds = new Set(enrollments.map(e => e.course));
        this.enrolledCourseProgress = enrollments.reduce((map, enrollment) => {
          map[enrollment.course] = enrollment.progress_percentage;
          return map;
        }, {} as Record<number, number>);
        console.log('Enrolled course IDs Set:', this.enrolledCourseIds);
        this.fetchCourses();
      },
      error: (err) => {
        console.error('Error loading enrollments (user might not be logged in or token expired)', err);
        this.fetchCourses();
      }
    });
  }

  fetchCourses(): void {
    this.learningService.getCourses().subscribe({
      next: (data) => {
        this.allCourses = data;
        this.filterCourses();
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error loading courses', err);
        this.isLoading = false;
      }
    });
  }

  setTab(tab: 'enrolled' | 'explore'): void {
    this.activeTab = tab;
    this.filterCourses();
  }

  filterCourses(): void {
    if (this.activeTab === 'enrolled') {
      this.displayedCourses = this.allCourses.filter(c => this.enrolledCourseIds.has(c.id!));
    } else {
      this.displayedCourses = this.allCourses.filter(c => !this.enrolledCourseIds.has(c.id!));
    }
  }

  showSuccessPopup = false;
  courseToDrop: number | null = null;

  viewDetails(courseId: number): void {
    this.router.navigate(['/learning/course-details', courseId]);
  }

  enroll(courseId: number): void {
    if (!this.authService.isLoggedIn) {
      this.router.navigate(['/signin']);
      return;
    }

    this.learningService.enrollUser(courseId).subscribe({
      next: () => {
        this.showSuccessPopup = true;
        setTimeout(() => {
          this.showSuccessPopup = false;
        }, 3000);

        this.enrolledCourseIds.add(courseId);
        this.enrolledCourseProgress[courseId] = 0;
        this.filterCourses();
      },
      error: (err) => {
        console.error('Error during registration', err);
        if (err.status === 401) {
          alert(this.transloco.translate('learning.alerts.loginToEnroll'));
          this.router.navigate(['/signin']);
        } else if (err.status === 400 && err.error?.error?.includes('already enrolled')) {
          alert(this.transloco.translate('learning.alerts.alreadyEnrolled'));
        } else {
          alert(this.transloco.translate('learning.alerts.enrollFailed'));
        }
      }
    });
  }

  unenroll(courseId: number): void {
    this.courseToDrop = courseId;
  }

  cancelDrop(): void {
    this.courseToDrop = null;
  }

  confirmDrop(): void {
    if (this.courseToDrop !== null) {
      const courseId = this.courseToDrop;
      this.learningService.unEnrollUser(courseId).subscribe({
        next: () => {
          this.enrolledCourseIds.delete(courseId);
          delete this.enrolledCourseProgress[courseId];
          this.filterCourses();
          this.courseToDrop = null;
        },
        error: (err) => {
          console.error('Error unenrolling', err);
          alert(this.transloco.translate('learning.alerts.dropFailed'));
          this.courseToDrop = null;
        }
      });
    }
  }
}
