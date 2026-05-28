import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';
import { Message } from '../../../services/chat.service';
import { IdentityService } from '../../../services/identity.service';

@Component({
  selector: 'app-chat-message-item',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './chat-message-item.component.html',
  styleUrl: './chat-message-item.component.css'
})
export class ChatMessageItemComponent {
  @Input() msg!: Message;
  @Input() currentUser: any;
  @Input() isSelected: boolean = false;
  @Input() isGroup: boolean = false;
  @Input() repliedMessage: Message | null = null;
  @Input() repliedSenderName: string = '';

  @Output() messageClicked = new EventEmitter<void>();
  @Output() reportClicked = new EventEmitter<Event>();
  @Output() replyClicked = new EventEmitter<Message>();

  constructor(public identityService: IdentityService) {}

  onMessageClick() { this.messageClicked.emit(); }
  onReportClick(event: Event) {
    this.reportClicked.emit(event);
  }

  onReplyClick(event: Event) {
    event.stopPropagation();
    this.replyClicked.emit(this.msg);
  }
}
