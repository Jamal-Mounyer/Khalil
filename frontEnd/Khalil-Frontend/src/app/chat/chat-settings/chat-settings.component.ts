import { Component, Input, Output, EventEmitter, OnInit, OnChanges, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AdminService } from '../../services/admin.service';
import { ChatService } from '../../services/chat.service';
import { ChatApiService } from '../../services/chat-api.service';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';

@Component({
  selector: 'app-chat-settings',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ConfirmModalComponent, ToastNotificationComponent],
  templateUrl: './chat-settings.component.html',
  styleUrl: './chat-settings.component.css'
})
export class ChatSettingsComponent implements OnInit, OnChanges {
  @Input() activeChat: any = null;
  @Input() currentUser: any = null;
  @Output() groupDeleted = new EventEmitter<void>();

  groupSettings: any = {
    is_closed_enroll: false,
    is_only_admins_chat: false
  };
  groupNameInput: string = '';
  isSavingGroupSettings: boolean = false;
  isDeletingGroup: boolean = false;
  showDeleteConfirmModal: boolean = false;
  showToast: boolean = false;
  toastMessage: string = '';
  groupMembers: any[] = [];
  groupThumbnailPreview: string | null = null;
  selectedThumbnailFile: File | null = null;

  constructor(
    private adminService: AdminService,
    private chatService: ChatService,
    private chatApiService: ChatApiService,
    private transloco: TranslocoService
  ) { }

  ngOnInit(): void {
    if (this.activeChat) {
      this.loadSettings();
    }
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['activeChat'] && this.activeChat) {
      this.loadSettings();
    }
  }

  loadSettings(): void {
    if (!this.activeChat?.id) return;

    this.groupNameInput = this.activeChat.group_name || '';

    if (this.activeChat.group_icon) {
      this.groupThumbnailPreview = this.activeChat.group_icon;
    }

    this.adminService.getGroupSettings(this.activeChat.id).subscribe({
      next: (settings) => {
        this.groupSettings = settings;
        if (settings.group_icon_url) {
          this.groupThumbnailPreview = settings.group_icon_url;
          this.activeChat.group_icon = settings.group_icon_url;
        } else if (settings.group_icon) {
          this.groupThumbnailPreview = settings.group_icon;
          this.activeChat.group_icon = settings.group_icon;
        }
      },
      error: (err) => console.error('Error fetching group settings:', err)
    });

    this.chatApiService.fetchGroupMembers(this.activeChat.id).subscribe({
      next: (members) => this.groupMembers = members,
      error: (err) => console.error('Error fetching members for settings check:', err)
    });
  }

  isCurrentUserAdmin(): boolean {
    if (!this.activeChat?.group_name || !this.currentUser) return false;
    if (this.isCurrentUserGroupOwner()) return true;
    const membership = this.groupMembers.find(m => m.user === this.currentUser.id);
    return membership?.role === 'group admin';
  }

  isCurrentUserGroupOwner(): boolean {
    if (!this.activeChat || !this.currentUser) return false;
    return this.activeChat.created_by === this.currentUser.id;
  }

  canManageGroup(): boolean {
    return this.isCurrentUserGroupOwner() || this.isCurrentUserAdmin();
  }

  onGroupThumbnailSelected(event: any): void {
    const file = event.target.files[0];
    if (file) {
      this.selectedThumbnailFile = file;
      const reader = new FileReader();
      reader.onload = () => {
        this.groupThumbnailPreview = reader.result as string;
      };
      reader.readAsDataURL(file);
    }
  }

  displayToast(message: string) {
    this.toastMessage = message;
    this.showToast = true;
    setTimeout(() => {
      this.showToast = false;
    }, 3000);
  }

  saveGroupSettings(): void {
    if (!this.activeChat) return;
    this.isSavingGroupSettings = true;
    const settingsData = new FormData();
    settingsData.append('is_closed_enroll', String(this.groupSettings.is_closed_enroll));
    settingsData.append('is_only_admins_chat', String(this.groupSettings.is_only_admins_chat));

    if (this.selectedThumbnailFile) {
      settingsData.append('group_icon', this.selectedThumbnailFile);
    }

    this.adminService.updateGroupSettings(this.activeChat.id, settingsData).subscribe({
      next: (updatedSettings) => {
        this.isSavingGroupSettings = false;
        this.activeChat.settings = { ...this.activeChat.settings, ...this.groupSettings };
        if (updatedSettings.group_icon_url) {
          this.groupThumbnailPreview = updatedSettings.group_icon_url;
          this.activeChat.group_icon = updatedSettings.group_icon_url;
        } else if (updatedSettings.group_icon) {
          this.groupThumbnailPreview = updatedSettings.group_icon;
          this.activeChat.group_icon = updatedSettings.group_icon;
        }
        this.selectedThumbnailFile = null;
        this.displayToast(this.transloco.translate('chats.messages.toastSaveSettingsSuccess'));
      },
      error: (err) => {
        console.error('Error saving group settings:', err);
        this.isSavingGroupSettings = false;
        alert(this.transloco.translate('chats.messages.errorSaveSettings'));
      }
    });
  }

  renameGroup(): void {
    if (!this.activeChat || !this.groupNameInput.trim()) return;
    this.adminService.updateGroupChatName(this.activeChat.id, this.groupNameInput.trim()).subscribe({
      next: (group) => {
        this.activeChat.group_name = group.group_name;
      },
      error: (err) => {
        console.error('Error renaming group:', err);
        alert(this.transloco.translate('chats.messages.errorRename'));
      }
    });
  }

  deleteGroup(): void {
    if (!this.activeChat) return;
    this.showDeleteConfirmModal = true;
  }

  confirmDeleteGroup(): void {
    this.showDeleteConfirmModal = false;
    this.isDeletingGroup = true;
    this.adminService.deleteGroupChat(this.activeChat.id).subscribe({
      next: () => {
        this.isDeletingGroup = false;
        this.groupDeleted.emit();
        this.chatService.refreshChatLists();
      },
      error: (err) => {
        console.error('Error deleting group:', err);
        this.isDeletingGroup = false;
        alert(this.transloco.translate('chats.messages.errorDeleteGroup'));
      }
    });
  }

  cancelDeleteGroup(): void {
    this.showDeleteConfirmModal = false;
  }
}
