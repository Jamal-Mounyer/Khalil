import { Routes } from '@angular/router';
import { LandingPageComponent } from './public/landing-page/landing-page.component';
import { IslamicCalnderComponent } from './public/islamic-calnder/islamic-calnder.component';

export const routes: Routes = [
      { path: '', component: LandingPageComponent },
      { path: 'calendar', component: IslamicCalnderComponent }
];
