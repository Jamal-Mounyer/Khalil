import { Component } from '@angular/core';
import { RouterOutlet, Router } from '@angular/router';
import { CommonModule } from '@angular/common';
import { NavbarComponent } from './shared/navbar/navbar.component';
import { AdminNavbarComponent } from './shared/admin-navbar/admin-navbar.component';
import { ChatbotComponent } from './AI-chat/chatbot/chatbot.component';
import { AuthService } from './services/auth.service';
import { ThemeService } from './services/theme.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, NavbarComponent, AdminNavbarComponent, CommonModule, ChatbotComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  title = 'Khalil';
  isChatbotOpen = false;
  isAdmin = false;

  constructor(
    public authService: AuthService, 
    private router: Router,
    private themeService: ThemeService
  ) {}

  ngOnInit() {
    this.authService.isLoggedIn$.subscribe(loggedIn => {
      if (loggedIn) {
        this.authService.getSettings().subscribe({
          next: (settings) => {
            if (settings.theme) {
              this.themeService.setTheme(settings.theme);
            }
          }
        });

        this.authService.getProfile().subscribe({
          next: (user) => {
            this.isAdmin = user.role === 'admin' || user.role === 'au';
          },
          error: () => this.isAdmin = false
        });
      } else {
        this.isAdmin = false;
      }
    });
  }

  toggleChatbot() {
    if (this.authService.isLoggedIn) {
      this.isChatbotOpen = !this.isChatbotOpen;
    } else {
      this.router.navigate(['/signin']);
    }
  }
}
