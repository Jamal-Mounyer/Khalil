import { Component, OnInit, OnChanges, Input, OnDestroy, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, Chat, Message, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
import { IdentityService } from '../../services/identity.service';
import { Subscription } from 'rxjs';

@Component({
  selector: 'app-chat-messages',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat-messages.component.html',
  styleUrl: './chat-messages.component.css'
})
export class ChatMessagesComponent implements OnInit, OnChanges, OnDestroy {
  @Input() activeChat: any = null;
  @Output() backToContacts = new EventEmitter<void>();

  messages: Message[] = [];
  newMessage: string = '';
  currentUser: any = null;
  isLoadingHistory: boolean = false;

  errorMessage: string = '';
  showErrorModal: boolean = false;

  private subscriptions: Subscription = new Subscription();

  constructor(
    private chatService: ChatService,
    private authService: AuthService,
    private chatApiService: ChatApiService,
    public identityService: IdentityService
  ) { }

  goBack(): void {
    this.backToContacts.emit();
  }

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

    this.subscriptions.add(
      this.chatService.groupSettings$.subscribe(update => {
        if (this.activeChat && this.activeChat.group_name && this.activeChat.id === update.groupId) {
          this.activeChat.is_only_admins_chat = update.settings.is_only_admins_chat;
        }
      })
    );

    this.subscriptions.add(
      this.chatService.errors$.subscribe(error => {
        if (error.message && typeof error.message === 'string') {
          this.showError(error.message);
        } else if (error.message && error.message.permission) {
          this.showError(error.message.permission);
        }
      })
    );
  }

  showError(msg: string): void {
    this.errorMessage = msg;
    this.showErrorModal = true;
  }

  closeErrorModal(): void {
    this.showErrorModal = false;
    this.errorMessage = '';
  }

  ngOnChanges(): void {
    if (this.activeChat) {
      this.isLoadingHistory = true;
      this.messages = [];

      const fetchObs = this.activeChat.group_name
        ? this.chatApiService.fetchGroupMessages(this.activeChat.id)
        : (this.activeChat.id ? this.chatApiService.fetchPrivateMessages(this.activeChat.id) : null);

      if (!fetchObs) {
        this.isLoadingHistory = false;
        return;
      }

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

  getChatPartnerName(): string {
    if (!this.activeChat || !this.currentUser) return '';
    if (this.activeChat.group_name) return this.activeChat.group_name;

    const otherId = this.activeChat.first_side === this.currentUser.id ? this.activeChat.second_side : this.activeChat.first_side;
    return this.identityService.getUserName(otherId);
  }

  getUserName(userId: number): string {
    return this.identityService.getUserName(userId);
  }

  getOtherPartnerId(): number {
    if (!this.activeChat || !this.currentUser) return -1;
    if (this.activeChat.group_name) return -1;
    return this.activeChat.first_side === this.currentUser.id ? this.activeChat.second_side : this.activeChat.first_side;
  }

  getAvatarUrl(name: string): string {
    return this.identityService.getAvatarUrl(name);
  }

  getGroupAvatarUrl(name: string): string {
    return this.identityService.getGroupAvatarUrl(name);
  }

  private scrollToBottom(): void {
    setTimeout(() => {
      const el = document.querySelector('.messages-container');
      if (el) el.scrollTop = el.scrollHeight;
    }, 100);
  }

  showGroupInfo: boolean = false;
  groupMembers: any[] = [];
  blockedMembers: any[] = [];
  isLoadingMembers: boolean = false;

  toggleGroupInfo(): void {
    this.showGroupInfo = !this.showGroupInfo;
    if (this.showGroupInfo && this.activeChat?.group_name) {
      this.loadGroupData();
    }
  }

  loadGroupData(): void {
    this.isLoadingMembers = true;
    this.chatApiService.fetchGroupMembers(this.activeChat.id).subscribe({
      next: (members) => {
        this.groupMembers = members;
        this.isLoadingMembers = false;
      },
      error: (err) => {
        console.error('Error fetching members:', err);
        this.isLoadingMembers = false;
      }
    });

    if (this.isCurrentUserAdmin()) {
      this.chatApiService.fetchBlockedMembers(this.activeChat.id).subscribe({
        next: (blocked) => this.blockedMembers = blocked,
        error: (err) => console.error('Error fetching blocked:', err)
      });
    }
  }

  isCurrentUserAdmin(): boolean {
    if (!this.activeChat?.group_name || !this.currentUser) return false;
    const membership = this.groupMembers.find(m => m.user === this.currentUser.id);
    return membership?.role === 'group admin';
  }

  blockUser(userId: number): void {
    if (!confirm('Are you sure you want to block this user? They will be removed from the group.')) return;
    this.chatApiService.blockGroupMember(this.activeChat.id, userId).subscribe({
      next: () => {
        this.loadGroupData();
      },
      error: (err) => {
        const errorMsg = err.error?.error || err.error?.detail || err.error?.message || 'Unknown error';
        this.showError('Could not block user: ' + errorMsg);
      }
    });
  }

  unblockUser(userId: number): void {
    this.chatApiService.unblockGroupMember(this.activeChat.id, userId).subscribe({
      next: () => {
        this.loadGroupData();
      },
      error: (err) => alert('Could not unblock user.')
    });
  }

  isBlocked(userId: number): boolean {
    return this.blockedMembers.some(m => m.user === userId);
  }

  canSendMessages(): boolean {
    if (!this.activeChat || !this.currentUser) return false;

    // If it's a private chat, anyone can send
    if (!this.activeChat.group_name) return true;

    // If it's an announcement-only group
    const settings = this.activeChat.settings;
    if (settings?.is_only_admins_chat) {
      // Strictly only explicit group admins can send messages
      return this.isCurrentUserAdmin();
    }

    return true;
  }

  showPrivateOptions: boolean = false;

  togglePrivateOptions(): void {
    this.showPrivateOptions = !this.showPrivateOptions;
  }

  blockPrivateUser(): void {
    if (!this.activeChat || this.activeChat.group_name) return;
    
    const partnerId = this.getOtherPartnerId();
    if (partnerId === -1) return;

    if (!confirm('Are you sure you want to block this user? They will no longer be able to message you.')) {
      this.showPrivateOptions = false;
      return;
    }

    this.authService.blockUser(partnerId).subscribe({
      next: () => {
        this.showPrivateOptions = false;
        alert('User successfully blocked.');
        this.goBack(); // Return to contacts since we blocked them
      },
      error: (err) => {
        console.error('Error blocking user:', err);
        const errorMsg = err.error?.error || err.error?.detail || err.error?.message || 'Unknown error';
        this.showError('Could not block user: ' + errorMsg);
        this.showPrivateOptions = false;
      }
    });
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }
}
