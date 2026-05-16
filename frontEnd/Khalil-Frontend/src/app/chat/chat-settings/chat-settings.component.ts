import { Component, Input, Output, EventEmitter, OnInit, OnChanges, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AdminService } from '../../services/admin.service';
import { ChatService } from '../../services/chat.service';
import { ChatApiService } from '../../services/chat-api.service';

@Component({
  selector: 'app-chat-settings',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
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
  groupMembers: any[] = [];

  constructor(
    private adminService: AdminService,
    private chatService: ChatService,
    private chatApiService: ChatApiService,
    private transloco: TranslocoService
  ) {}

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
    
    this.adminService.getGroupSettings(this.activeChat.id).subscribe({
      next: (settings) => {
        this.groupSettings = settings;
      },
      error: (err) => console.error('Error fetching group settings:', err)
    });

    // Also need membership for admin check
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

  saveGroupSettings(): void {
    if (!this.activeChat) return;
    this.isSavingGroupSettings = true;
    this.adminService.updateGroupSettings(this.activeChat.id, {
      is_closed_enroll: this.groupSettings.is_closed_enroll,
      is_only_admins_chat: this.groupSettings.is_only_admins_chat
    }).subscribe({
      next: () => {
        this.isSavingGroupSettings = false;
        this.activeChat.settings = { ...this.activeChat.settings, ...this.groupSettings };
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
    if (!confirm(this.transloco.translate('chats.messages.confirmDeleteGroup'))) return;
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
}
