import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';
import { IdentityService } from '../../../services/identity.service';

@Component({
  selector: 'app-chat-header',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './chat-header.component.html',
  styleUrl: './chat-header.component.css'
})
export class ChatHeaderComponent {
  @Input() activeChat: any;
  @Input() partnerName: string = '';
  @Input() otherPartnerId: number = -1;
  @Input() showPrivateOptions: boolean = false;

  @Output() backClicked = new EventEmitter<void>();
  @Output() toggleGroupInfo = new EventEmitter<void>();
  @Output() togglePrivateOptions = new EventEmitter<void>();
  @Output() blockUser = new EventEmitter<void>();

  constructor(public identityService: IdentityService) {}

  onBack() { this.backClicked.emit(); }
  onToggleGroupInfo() { this.toggleGroupInfo.emit(); }
  onTogglePrivateOptions() { this.togglePrivateOptions.emit(); }
  onBlockUser() { this.blockUser.emit(); }
}
