import { Component, OnInit, OnChanges, Input, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, Chat, Message, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { Subscription } from 'rxjs';

@Component({
  selector: 'app-chat-messages',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat-messages.component.html',
  styleUrl: './chat-messages.component.css'
})
export class ChatMessagesComponent implements OnInit, OnChanges, OnDestroy {
  @Input() activeChat: any = null; // Can be Chat or GroupChat

  messages: Message[] = [];
  newMessage: string = '';
  currentUser: any = null;
  isLoadingHistory: boolean = false;
  private subscriptions: Subscription = new Subscription();

  constructor(private chatService: ChatService, private authService: AuthService) { }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });

    this.subscriptions.add(
      this.chatService.messages$.subscribe(msg => {
        if (this.activeChat && msg.chat == this.activeChat.id) {
          this.messages = [...this.messages, msg];
          this.scrollToBottom();
        }
      })
    );
  }

  ngOnChanges(): void {
    if (this.activeChat) {
      this.isLoadingHistory = true;
      this.messages = [];

      const fetchObs = this.activeChat.group_name
        ? this.chatService.fetchGroupMessages(this.activeChat.id)
        : this.chatService.fetchPrivateMessages(this.activeChat.id);

      fetchObs.subscribe({
        next: (msgs) => {
          this.messages = msgs.reverse();
          this.isLoadingHistory = false;
          this.scrollToBottom();
        },
        error: (err) => {
          console.error('Error loading history:', err);
          this.isLoadingHistory = false;
        }
      });
    }
  }

  onSendMessage(): void {
    if (!this.newMessage.trim() || !this.activeChat || !this.currentUser) return;

    if (this.activeChat.group_name) {
      this.chatService.sendGroupMessage(this.activeChat.id, this.currentUser.id, this.newMessage);
    } else {
      this.chatService.sendMessage(this.activeChat.id, this.currentUser.id, this.newMessage);
    }

    this.newMessage = '';
    this.scrollToBottom();
  }

  private scrollToBottom(): void {
    setTimeout(() => {
      const el = document.querySelector('.messages-container');
      if (el) el.scrollTop = el.scrollHeight;
    }, 100);
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }
}
