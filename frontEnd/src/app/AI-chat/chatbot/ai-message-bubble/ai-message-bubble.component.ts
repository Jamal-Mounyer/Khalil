import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';

export interface Message {
  sender: 'user' | 'ai';
  content: string;
  time: Date;
}

@Component({
  selector: 'app-ai-message-bubble',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './ai-message-bubble.component.html',
  styleUrl: './ai-message-bubble.component.css'
})
export class AiMessageBubbleComponent {
  @Input() msg!: Message;
  @Input() isSelected: boolean = false;
  @Input() isTyping: boolean = false;

  @Output() messageClicked = new EventEmitter<void>();
  @Output() reportClicked = new EventEmitter<Event>();

  onMessageClick() {
    if (!this.isTyping) {
      this.messageClicked.emit();
    }
  }

  onReportClick(event: Event) {
    event.stopPropagation();
    this.reportClicked.emit(event);
  }
}
