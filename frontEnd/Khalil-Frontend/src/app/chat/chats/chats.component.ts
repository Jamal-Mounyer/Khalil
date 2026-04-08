import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ChatContactComponent } from '../chat-contact/chat-contact.component';
import { ChatMessagesComponent } from '../chat-messages/chat-messages.component';
import { ChatService, Chat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { Subscription } from 'rxjs';

import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-chats',
  standalone: true,
  imports: [CommonModule, ChatContactComponent, ChatMessagesComponent, FormsModule],
  templateUrl: './chats.component.html',
  styleUrl: './chats.component.css'
})
export class ChatsComponent implements OnInit, OnDestroy {
  activeChat: any = null;
  currentUser: any = null;
  private subscriptions: Subscription = new Subscription();

  showNewChatModal: boolean = false;
  newChatRecipientId: number | null = null;
  isCreating: boolean = false;

  constructor(
    private chatService: ChatService,
    private authService: AuthService
  ) { }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });

    this.chatService.connect();

    this.subscriptions.add(
      this.chatService.chats$.subscribe(chats => {
        if (chats.length > 0 && !this.activeChat) {
        }
      })
    );
  }

  onChatSelected(chat: any): void {
    this.activeChat = chat;
  }

  openNewChatModal(): void {
    this.showNewChatModal = true;
    this.newChatRecipientId = null;
  }

  closeNewChatModal(): void {
    this.showNewChatModal = false;
  }

  createNewChat(): void {
    if (!this.newChatRecipientId || !this.currentUser || this.isCreating) return;

    this.isCreating = true;
    this.chatService.createPrivateChat(this.newChatRecipientId, this.currentUser.id).subscribe({
      next: (newChat) => {
        this.isCreating = false;
        this.closeNewChatModal();
        this.onChatSelected(newChat);
      },
      error: (err) => {
        this.isCreating = false;
        alert('Could not create chat. Please check the User ID.');
      }
    });
  }

  ngOnDestroy(): void {
    this.chatService.disconnect();
    this.subscriptions.unsubscribe();
  }
}
