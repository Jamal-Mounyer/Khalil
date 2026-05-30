import { Component, OnInit, OnChanges, Input, OnDestroy, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { ChatService, Chat, Message, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
import { AdminService } from '../../services/admin.service';
import { IdentityService } from '../../services/identity.service';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';
import { Subscription } from 'rxjs';
import { PartcipentsComponent } from '../partcipents/partcipents.component';
import { ChatSettingsComponent } from '../chat-settings/chat-settings.component';
import { ChatHeaderComponent } from './chat-header/chat-header.component';
import { ChatMessageItemComponent } from './chat-message-item/chat-message-item.component';
import { ChatInputComponent } from './chat-input/chat-input.component';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-chat-messages',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    ToastNotificationComponent,
    TranslocoModule,
    PartcipentsComponent,
    ChatSettingsComponent,
    ChatHeaderComponent,
    ChatMessageItemComponent,
    ChatInputComponent,
    ConfirmModalComponent
  ],
  templateUrl: './chat-messages.component.html',
  styleUrl: './chat-messages.component.css'
})
export class ChatMessagesComponent implements OnInit, OnChanges, OnDestroy {
  @Input() activeChat: any = null;
  @Output() backToContacts = new EventEmitter<void>();

  messages: Message[] = [];
  newMessage: string = '';
  firstUnreadIndex: number | null = null;
  unreadCount: number = 0;
  currentUser: any = null;
  isLoadingHistory: boolean = false;
  currentUserMembership: any = null;
  replyingToMessage: Message | null = null;

  errorMessage: string = '';
  showErrorModal: boolean = false;
  showBlockPrivateConfirmModal: boolean = false;

  private subscriptions: Subscription = new Subscription();

  constructor(
    private chatService: ChatService,
    private authService: AuthService,
    private chatApiService: ChatApiService,
    private adminService: AdminService,
    public identityService: IdentityService,
    private http: HttpClient,
    private transloco: TranslocoService,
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
          if (msg.id) {
            this.chatService.markAsRead(this.activeChat.id, !!this.activeChat.group_name, msg.id);
          }
        }
      })
    );

    this.subscriptions.add(
      this.chatService.groupSettings$.subscribe(update => {
        if (this.activeChat && this.activeChat.group_name && this.activeChat.id === update.groupId) {
          this.activeChat.is_only_admins_chat = update.settings.is_only_admins_chat;
          this.activeChat.settings = {
            ...this.activeChat.settings,
            ...update.settings
          };

          if (update.settings.group_icon_url) {
            this.activeChat.group_icon_url = update.settings.group_icon_url;
          } else if (update.settings.group_icon) {
            this.activeChat.group_icon = update.settings.group_icon;
          }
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
      if (!this.activeChat.group_name) {
        const otherId = this.getOtherPartnerId();
        if (otherId !== -1) {
          this.identityService.ensureUser(otherId);
        }
      }

      this.isLoadingHistory = true;
      this.messages = [];
      this.replyingToMessage = null;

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
          this.messages.forEach(msg => this.identityService.ensureUser(msg.sender));
          this.isLoadingHistory = false;
          
          this.firstUnreadIndex = null;
          this.unreadCount = 0;
          const firstUnreadId = this.chatService.getFirstUnreadMessageId(this.activeChat.id, !!this.activeChat.group_name);
          if (firstUnreadId) {
            const idx = this.messages.findIndex(m => m.id === firstUnreadId);
            if (idx !== -1) {
              this.firstUnreadIndex = idx;
              this.unreadCount = this.messages.length - idx;
            }
          }

          this.scrollToBottom();
          
          if (this.messages.length > 0) {
            const lastMsg = this.messages[this.messages.length - 1];
            if (lastMsg && lastMsg.id) {
              this.chatService.markAsRead(this.activeChat.id, !!this.activeChat.group_name, lastMsg.id);
            }
          }
        },
        error: (err) => {
          console.error('Error loading history:', err);
          this.isLoadingHistory = false;
        }
      });

      if (this.activeChat.group_name) {
        this.chatApiService.fetchGroupMembers(this.activeChat.id).subscribe({
          next: (members) => {
            this.currentUserMembership = members.find((m: any) => m.user === this.currentUser?.id);
          }
        });
      }
    }
  }

  onSendMessage(): void {
    if (!this.newMessage.trim() || !this.activeChat || !this.currentUser) return;
    const replyToMessageId = this.replyingToMessage?.id ?? null;

    if (this.activeChat.group_name) {
      this.chatService.sendGroupMessage(this.activeChat.id, this.currentUser.id, this.newMessage, replyToMessageId);
    } else {
      this.chatService.sendMessage(this.activeChat.id, this.currentUser.id, this.newMessage, replyToMessageId);
    }

    this.newMessage = '';
    this.replyingToMessage = null;
    this.scrollToBottom();
  }

  selectReplyMessage(msg: Message): void {
    this.replyingToMessage = msg;
  }

  cancelReply(): void {
    this.replyingToMessage = null;
  }

  getReplyTarget(msg: Message): Message | null {
    if (!msg.reply_to_message) {
      return null;
    }

    return this.messages.find(message => message.id === msg.reply_to_message) || null;
  }

  getReplySenderName(msg: Message): string {
    const repliedMessage = this.getReplyTarget(msg);
    if (!repliedMessage) {
      return 'Original message';
    }

    return repliedMessage.sender_username || this.getUserName(repliedMessage.sender);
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
  activeGroupTab: 'participants' | 'settings' = 'participants';

  toggleGroupInfo(): void {
    this.showGroupInfo = !this.showGroupInfo;
    this.activeGroupTab = 'participants';
  }

  setGroupTab(tab: 'participants' | 'settings'): void {
    this.activeGroupTab = tab;
  }

  isCurrentUserAdmin(): boolean {
    if (!this.activeChat?.group_name || !this.currentUser) return false;
    if (this.isCurrentUserGroupOwner()) return true;
    return this.currentUserMembership?.role === 'group admin';
  }

  isCurrentUserGroupOwner(): boolean {
    if (!this.activeChat || !this.currentUser) return false;
    return this.activeChat.created_by === this.currentUser.id;
  }

  canManageGroup(): boolean {
    return this.isCurrentUserGroupOwner() || this.isCurrentUserAdmin();
  }

  isBlocked(userId: number): boolean {
    return false;
  }

  canSendMessages(): boolean {
    if (!this.activeChat || !this.currentUser) return false;

    if (!this.activeChat.group_name) return true;

    const isOnlyAdmins = this.activeChat.is_only_admins_chat || this.activeChat.settings?.is_only_admins_chat;
    if (isOnlyAdmins) {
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

    this.showPrivateOptions = false;
    this.showBlockPrivateConfirmModal = true;
  }

  confirmBlockPrivate(): void {
    const partnerId = this.getOtherPartnerId();
    if (partnerId === -1) return;

    this.showBlockPrivateConfirmModal = false;
    this.authService.blockUser(partnerId).subscribe({
      next: () => {
        alert(this.transloco.translate('chats.messages.alertBlockedSuccess'));
        this.goBack();
      },
      error: (err) => {
        console.error('Error blocking user:', err);
        const errorMsg = err.error?.error || err.error?.detail || err.error?.message || 'Unknown error';
        this.showError(this.transloco.translate('chats.messages.errorBlockPrivatePrefix') + errorMsg);
      }
    });
  }

  cancelBlockPrivate(): void {
    this.showBlockPrivateConfirmModal = false;
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  selectedMessage: any = null;
  showToast: boolean = false;
  toastMessage: string = '';

  toggleReportButton(msg: any): void {
    if (msg.sender !== this.currentUser?.id) {
      this.selectedMessage = this.selectedMessage === msg ? null : msg;
    }
  }

  reportMessage(msg: Message, event: Event): void {
    event.stopPropagation();
    const senderName = msg.sender_username || this.getUserName(msg.sender);
    const reportData = {
      type: 'inappropriate content',
      title: `reported meassage from(${senderName})`,
      content: msg.content
    };

    const token = localStorage.getItem('access_token');
    const headers = new HttpHeaders({ 'Authorization': `Bearer ${token}` });

    this.http.post('http://127.0.0.1:8000/api/report/', reportData, { headers }).subscribe({
      next: () => {
        this.toastMessage = this.transloco.translate('chats.messages.toastReportSuccess');
        this.showToast = true;
        this.selectedMessage = null;
        setTimeout(() => this.showToast = false, 3000);
      },
      error: (err) => {
        console.error('Error reporting message:', err);
      }
    });
  }
}
