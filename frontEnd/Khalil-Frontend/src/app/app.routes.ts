import { Routes } from '@angular/router';
import { LandingPageComponent } from './public/landing-page/landing-page.component';
import { ProfileComponent } from './auth/profile/profile.component';
import { IslamicCalnderComponent } from './public/islamic-calnder/islamic-calnder.component';
import { SignUpComponent } from './auth/sign-up/sign-up.component';
import { SignInComponent } from './auth/sign-in/sign-in.component';
import { ForgotPasswordComponent } from './auth/forgot-password/forgot-password.component';
import { ManageLearningContentComponent } from './admin/manage-learning-content/manage-learning-content.component';
import { CoursesComponent } from './learning/courses/courses.component';
import { CourseDetailsComponent } from './learning/course-details/course-details.component';
import { LessonComponent } from './learning/lesson/lesson.component';
import { CourseProgressComponent } from './learning/course-progress/course-progress.component';

export const routes: Routes = [
      { path: '', component: LandingPageComponent },
      { path: 'profile', component: ProfileComponent },
      { path: 'calendar', component: IslamicCalnderComponent },
      { path: 'signup', component: SignUpComponent },
      { path: 'signin', component: SignInComponent },
      { path: 'forgot-password', component: ForgotPasswordComponent },
      { path: 'admin/manage-learning-content', component: ManageLearningContentComponent },
      { path: 'learning/courses', component: CoursesComponent },
      { path: 'learning/course-details/:id', component: CourseDetailsComponent },
      { path: 'learning/lesson/:id', component: LessonComponent },
      { path: 'learning/course-progress', component: CourseProgressComponent },
      { path: 'community', component: LandingPageComponent },
];
