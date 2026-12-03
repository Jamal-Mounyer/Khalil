import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';

@Component({
  selector: 'app-chat-input',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
  templateUrl: './chat-input.component.html',
  styleUrl: './chat-input.component.css'
})
export class ChatInputComponent {
  @Input() message: string = '';
  @Input() replyToMessage: any = null;
  @Output() messageChange = new EventEmitter<string>();
  @Output() send = new EventEmitter<void>();
  @Output() cancelReply = new EventEmitter<void>();

  onSend() {
    if (this.message.trim()) {
      this.send.emit();
    }
  }

  onInputChange(val: string) {
    this.message = val;
    this.messageChange.emit(val);
  }

  onCancelReply() {
    this.cancelReply.emit();
  }
}
