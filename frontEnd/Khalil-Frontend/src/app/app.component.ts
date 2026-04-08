import { Component } from '@angular/core';
import { RouterOutlet, Router } from '@angular/router';
import { CommonModule } from '@angular/common';
import { NavbarComponent } from './shared/navbar/navbar.component';
import { ChatbotComponent } from './AI-chat/chatbot/chatbot.component';
import { AuthService } from './services/auth.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, NavbarComponent, CommonModule, ChatbotComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  title = 'Khalil';
  isChatbotOpen = false;

  constructor(public authService: AuthService, private router: Router) {}

  toggleChatbot() {
    if (this.authService.isLoggedIn) {
      this.isChatbotOpen = !this.isChatbotOpen;
    } else {
      this.router.navigate(['/signin']);
    }
  }
}
