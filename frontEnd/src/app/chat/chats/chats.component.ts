import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { ChatContactComponent } from '../chat-contact/chat-contact.component';
import { ChatMessagesComponent } from '../chat-messages/chat-messages.component';
import { ChatService, Chat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
import { Subscription, Subject } from 'rxjs';
import { debounceTime, distinctUntilChanged, switchMap, take } from 'rxjs/operators';

import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-chats',
  standalone: true,
  imports: [CommonModule, ChatContactComponent, ChatMessagesComponent, FormsModule, TranslocoModule],
  templateUrl: './chats.component.html',
  styleUrl: './chats.component.css'
})
export class ChatsComponent implements OnInit, OnDestroy {
  activeChat: any = null;
  currentUser: any = null;
  private subscriptions: Subscription = new Subscription();

  showNewChatModal: boolean = false;
  searchType: 'user' | 'group' = 'user';

  newChatRecipientId: number | null = null;
  isCreating: boolean = false;

  searchQuery: string = '';
  searchResults: any[] = [];
  private searchSubject = new Subject<{ query: string, type: 'user' | 'group' }>();

  constructor(
    private chatService: ChatService,
    private authService: AuthService,
    private chatApiService: ChatApiService,
    private transloco: TranslocoService,
  ) { }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });

    this.chatService.connect();
    this.chatService.refreshChatLists();

    this.subscriptions.add(
      this.chatService.chats$.subscribe(chats => {
        if (chats.length > 0 && !this.activeChat) {
        }
      })
    );

    this.subscriptions.add(
      this.searchSubject.pipe(
        debounceTime(300),
        distinctUntilChanged((prev, curr) => prev.query === curr.query && prev.type === curr.type),
        switchMap(({ query, type }) => {
          if (query.length < 2) return [];
          return type === 'user' ? this.chatApiService.searchUsers(query) : this.chatApiService.searchGroups(query);
        })
      ).subscribe({
        next: (results) => {
          this.searchResults = results;
        },
        error: (err) => {
          console.error('Search error:', err);
          this.searchResults = [];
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
    this.searchType = 'user';
    this.newChatRecipientId = null;
    this.searchQuery = '';
    this.searchResults = [];
  }

  closeNewChatModal(): void {
    this.showNewChatModal = false;
  }

  setSearchType(type: 'user' | 'group'): void {
    this.searchType = type;
    this.searchQuery = '';
    this.searchResults = [];
    this.searchSubject.next({ query: '', type: this.searchType });
  }

  onSearchChange(): void {
    this.searchSubject.next({ query: this.searchQuery, type: this.searchType });
  }

  selectItem(item: any): void {
    if (this.searchType === 'user') {
      this.selectUser(item);
    } else {
      this.selectGroup(item);
    }
  }

  selectUser(user: any): void {
    this.newChatRecipientId = user.id;

    this.chatService.chats$.pipe(take(1)).subscribe(chats => {
      const existingChat = chats.find(c =>
        c.first_side === user.id || c.second_side === user.id
      );

      if (existingChat) {
        this.onChatSelected(existingChat);
        this.closeNewChatModal();
      } else {
        this.createNewChat();
      }
    });
  }

  selectGroup(group: any): void {
    if (this.isCreating) return;
    this.isCreating = true;

    this.chatApiService.joinGroup(group.id).subscribe({
      next: () => {
        this.isCreating = false;
        this.closeNewChatModal();
        this.chatService.refreshChatLists();
      },
      error: (err) => {
        this.isCreating = false;
        console.error('Error joining group:', err);
        alert(err.error?.detail || err.error?.error || this.transloco.translate('chats.joinGroupFailed'));
      }
    });
  }


  createNewChat(): void {
    if (!this.newChatRecipientId || !this.currentUser || this.isCreating) return;

    this.isCreating = true;
    const recipientId = this.newChatRecipientId;

    this.authService.addToContactList(recipientId).subscribe({
      next: () => {
        this.isCreating = false;
        this.closeNewChatModal();
        this.chatService.refreshChatLists();

        const sub = this.chatService.chats$.subscribe(chats => {
          const chat = chats.find(c =>
            c.first_side === recipientId || c.second_side === recipientId
          );
          if (chat) {
            this.onChatSelected(chat);
            sub.unsubscribe();
          }
        });
        setTimeout(() => sub.unsubscribe(), 5000);
      },
      error: (err) => {
        this.isCreating = false;
        this.chatService.refreshChatLists();

        const sub = this.chatService.chats$.subscribe(chats => {
          const chat = chats.find(c =>
            c.first_side === recipientId || c.second_side === recipientId
          );
          if (chat) {
            this.onChatSelected(chat);
            this.closeNewChatModal();
            sub.unsubscribe();
          }
        });

        setTimeout(() => {
          if (!sub.closed) {
            sub.unsubscribe();
            console.error('Create chat error:', err);
            alert(this.transloco.translate('chats.startChatFailed'));
          }
        }, 2000);
      }
    });
  }

  ngOnDestroy(): void {
    this.chatService.disconnect();
    this.subscriptions.unsubscribe();
  }
}
