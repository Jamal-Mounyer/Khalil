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

  public getGroupAvatarUrl(): string {
    if (!this.activeChat || !this.activeChat.group_name) {
      return this.identityService.getGroupAvatarUrl('');
    }

    const groupImage = this.activeChat.group_icon_url || this.activeChat.group_icon;
    if (groupImage) {
      return groupImage.startsWith('http') ? groupImage : `http://127.0.0.1:8000${groupImage}`;
    }

    return this.identityService.getGroupAvatarUrl(this.activeChat.group_name);
  }

  onBack() { this.backClicked.emit(); }
  onToggleGroupInfo() { this.toggleGroupInfo.emit(); }
  onTogglePrivateOptions() { this.togglePrivateOptions.emit(); }
  onBlockUser() { this.blockUser.emit(); }
}
