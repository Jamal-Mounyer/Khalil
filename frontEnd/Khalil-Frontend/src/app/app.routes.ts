import { Routes } from '@angular/router';
import { LandingPageComponent } from './public/landing-page/landing-page.component';
import { IslamicCalnderComponent } from './public/islamic-calnder/islamic-calnder.component';
import { SignUpComponent } from './auth/sign-up/sign-up.component';
import { SignInComponent } from './auth/sign-in/sign-in.component';
import { ForgotPasswordComponent } from './auth/forgot-password/forgot-password.component';
import { ManageLearningContentComponent } from './admin/manage-learning-content/manage-learning-content.component';

export const routes: Routes = [
      { path: '', component: LandingPageComponent },
      { path: 'calendar', component: IslamicCalnderComponent },
      { path: 'signup', component: SignUpComponent },
      { path: 'signin', component: SignInComponent },
      { path: 'forgot-password', component: ForgotPasswordComponent },
      { path: 'admin/manage-learning-content', component: ManageLearningContentComponent }
];
