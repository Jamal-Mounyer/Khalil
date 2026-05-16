import { Component, OnInit } from '@angular/core';
import { RouterLink, RouterLinkActive, Router } from '@angular/router';
import { CommonModule } from '@angular/common';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AuthService } from '../../services/auth.service';
import { ThemeService } from '../../services/theme.service';
import { applyDocumentLangDir, profileSettingFromTranslocoLang } from '../../i18n/profile-language';
import { Observable } from 'rxjs';

@Component({
  selector: 'app-navbar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, CommonModule, TranslocoModule],
  templateUrl: './navbar.component.html',
  styleUrl: './navbar.component.css'
})
export class NavbarComponent implements OnInit {
  isMenuOpen = false;
  isLoggedIn$: Observable<boolean>;

  constructor(
    private authService: AuthService,
    private router: Router,
    public themeService: ThemeService,
    readonly transloco: TranslocoService,
  ) {
    this.isLoggedIn$ = this.authService.isLoggedIn$;
  }

  ngOnInit(): void { }

  toggleMenu() {
    this.isMenuOpen = !this.isMenuOpen;
  }

  closeMenu() {
    this.isMenuOpen = false;
  }

  onLogout() {
    this.authService.logout().subscribe({
      next: () => {
        this.closeMenu();
        this.router.navigate(['/']);
      },
      error: (err) => {
        console.error('Logout failed', err);
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        this.router.navigate(['/signin']);
      }
    });
  }

  isActive(path: string): boolean {
    return this.router.url.startsWith(path);
  }

  get langToggleChar(): string {
    return this.transloco.getActiveLang() === 'ar' ? 'E' : 'ع';
  }

  toggleLanguage(): void {
    const current = this.transloco.getActiveLang() as 'en' | 'ar';
    const next: 'en' | 'ar' = current === 'ar' ? 'en' : 'ar';
    this.transloco.setActiveLang(next);
    applyDocumentLangDir(next);

    if (this.authService.isLoggedIn) {
      const theme =
        (localStorage.getItem('user-theme') as 'white theme' | 'black theme' | null) || 'white theme';
      const fd = new FormData();
      fd.append('theme', theme);
      fd.append('language', profileSettingFromTranslocoLang(next));
      this.authService.updateSettings(fd).subscribe({
        error: (err) => console.error('Failed to persist language preference', err),
      });
    }

    this.closeMenu();
  }
}
