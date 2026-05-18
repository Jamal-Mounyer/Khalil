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
  @Output() messageChange = new EventEmitter<string>();
  @Output() send = new EventEmitter<void>();

  onSend() {
    this.send.emit();
    this.message = '';
    this.messageChange.emit(this.message);
  }
}
