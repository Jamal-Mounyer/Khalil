import { Component, Input, Output, EventEmitter } from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';
import { CommonModule } from '@angular/common';

export interface ChatSession {
  id: number;
  title: string;
  lastMessage?: string;
  time: Date;
  messages: any[];
}

@Component({
  selector: 'app-chatbot-history',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './chatbot-history.component.html',
  styleUrl: './chatbot-history.component.css'
})
export class ChatbotHistoryComponent {
  @Input() sessions: ChatSession[] = [];
  @Input() activeSessionId: number | null = null;
  @Output() selectSession = new EventEmitter<number>();
  @Output() newChat = new EventEmitter<void>();

  onSelect(sessionId: number) {
    this.selectSession.emit(sessionId);
  }

  onNewChat() {
    this.newChat.emit();
  }
}
