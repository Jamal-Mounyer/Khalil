import { Component, OnInit, Output, EventEmitter, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, Chat, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { Observable } from 'rxjs';

@Component({
  selector: 'app-chat-contact',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat-contact.component.html',
  styleUrl: './chat-contact.component.css'
})
export class ChatContactComponent implements OnInit {
  @Input() activeChat: any = null;
  @Output() chatSelected = new EventEmitter<any>();
  @Output() openNewChat = new EventEmitter<void>();
  
  chats$: Observable<Chat[]>;
  groups$: Observable<GroupChat[]>;
  currentUser: any = null;
  activeTab: 'dm' | 'groups' | 'explore' = 'dm';

  constructor(private chatService: ChatService, private authService: AuthService) {
    this.chats$ = this.chatService.chats$;
    this.groups$ = this.chatService.groups$;
  }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });
  }

  selectChat(chat: any): void {
    this.chatSelected.emit(chat);
  }

  openNewChatModal(): void {
    this.openNewChat.emit();
  }

  getDisplayName(chat: Chat): string {
    if (!this.currentUser) return `Chat ${chat.id}`;
    const otherId = chat.first_side === this.currentUser.id ? chat.second_side : chat.first_side;
    return `User ${otherId}`;
  }

  setTab(tab: 'dm' | 'groups' | 'explore'): void {
    this.activeTab = tab;
  }
}
