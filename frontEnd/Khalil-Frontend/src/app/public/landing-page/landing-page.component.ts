import { Component, OnDestroy, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FooterComponent } from '../../shared/footer/footer.component';
import { HttpClient } from '@angular/common/http';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';
import { applyDocumentLangDir } from '../../i18n/profile-language';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-landing-page',
  standalone: true,
  imports: [RouterLink, FooterComponent, TranslocoModule],
  templateUrl: './landing-page.component.html',
  styleUrl: './landing-page.component.css',
})
export class LandingPageComponent implements OnInit, OnDestroy {
  notificationMessage: string | null = null;
  direction: 'ltr' | 'rtl' = 'ltr';

  private langSub?: Subscription;

  constructor(
    private http: HttpClient,
    private transloco: TranslocoService,
    public authService: AuthService,
  ) {}

  ngOnInit() {
    this.syncDir(this.transloco.getActiveLang());
    this.langSub = this.transloco.langChanges$.subscribe((lang) => this.syncDir(lang));

    this.http.get<any>('https://ummahapi.com/api/today-hijri').subscribe({
      next: (res) => {
        if (res && res.success && res.data && res.data.hijri) {
          const month = res.data.hijri.month;
          const day = res.data.hijri.day;

          if ((month === 11 && day === 27) || (month === 10 && [1, 2, 3, 4].includes(day))) {
            this.notificationMessage = this.transloco.translate('home.notifications.eidFitr');
          } else if (month === 12 && [10, 11, 12, 13].includes(day)) {
            this.notificationMessage = this.transloco.translate('home.notifications.eidAdha');
          } else if (month === 9 && [1, 2, 3].includes(day)) {
            this.notificationMessage = this.transloco.translate('home.notifications.ramadan');
          }

          if (this.notificationMessage) {
            setTimeout(() => {
              this.notificationMessage = null;
            }, 8000);
          }
        }
      },
      error: (err) => console.error('Failed to fetch Hijri date', err),
    });
  }

  ngOnDestroy() {
    this.langSub?.unsubscribe();
  }

  private syncDir(lang: string): void {
    const t: 'en' | 'ar' = lang === 'ar' ? 'ar' : 'en';
    this.direction = t === 'ar' ? 'rtl' : 'ltr';
    applyDocumentLangDir(t);
  }
}
