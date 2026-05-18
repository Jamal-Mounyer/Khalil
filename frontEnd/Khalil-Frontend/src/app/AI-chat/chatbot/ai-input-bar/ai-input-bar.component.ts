import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';

@Component({
  selector: 'app-ai-input-bar',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
  templateUrl: './ai-input-bar.component.html',
  styleUrl: './ai-input-bar.component.css'
})
export class AiInputBarComponent {
  @Input() message: string = '';
  @Input() isTyping: boolean = false;
  
  @Output() messageChange = new EventEmitter<string>();
  @Output() send = new EventEmitter<void>();

  onSend() {
    if (this.message.trim() && !this.isTyping) {
      this.send.emit();
    }
  }

  onInputChange(val: string) {
    this.messageChange.emit(val);
  }
}
