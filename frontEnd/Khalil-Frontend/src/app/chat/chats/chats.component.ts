import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ChatContactComponent } from '../chat-contact/chat-contact.component';
import { ChatMessagesComponent } from '../chat-messages/chat-messages.component';
import { ChatService, Chat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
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
    private authService: AuthService,
    private chatApiService: ChatApiService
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

  deselectChat(): void {
    this.activeChat = null;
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

    const recipientId = this.newChatRecipientId;
    this.chatApiService.createPrivateChat(recipientId, this.currentUser.id).subscribe({
      next: () => {
        this.isCreating = false;
        this.closeNewChatModal();

        this.subscriptions.add(
          this.chatService.chats$.subscribe(chats => {
            const newChatAccount = chats.find(c =>
              c.first_side === recipientId || c.second_side === recipientId
            );
            if (newChatAccount) {
              this.onChatSelected(newChatAccount);
            }
          })
        );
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
