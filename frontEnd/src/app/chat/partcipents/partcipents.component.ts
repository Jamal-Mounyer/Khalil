import { Component, Input, OnInit, OnChanges, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { ChatApiService } from '../../services/chat-api.service';
import { AdminService } from '../../services/admin.service';
import { IdentityService } from '../../services/identity.service';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-partcipents',
  standalone: true,
  imports: [CommonModule, TranslocoModule, ConfirmModalComponent],
  templateUrl: './partcipents.component.html',
  styleUrl: './partcipents.component.css'
})
export class PartcipentsComponent implements OnInit, OnChanges {
  @Input() activeChat: any = null;
  @Input() currentUser: any = null;

  groupMembers: any[] = [];
  blockedMembers: any[] = [];
  isLoadingMembers: boolean = false;
  hasLeftGroup: boolean = false;
  isLeavingGroup: boolean = false;

  constructor(
    private chatApiService: ChatApiService,
    private adminService: AdminService,
    public identityService: IdentityService,
    private transloco: TranslocoService
  ) {}

  ngOnInit(): void {
    if (this.activeChat) {
      this.loadGroupData();
    }
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['activeChat'] && this.activeChat) {
      this.loadGroupData();
    }
  }

  loadGroupData(): void {
    if (!this.activeChat?.id) return;
    
    this.hasLeftGroup = false;
    this.isLoadingMembers = true;
    this.chatApiService.fetchGroupMembers(this.activeChat.id).subscribe({
      next: (members) => {
        this.groupMembers = members;
        members.forEach(member => this.identityService.ensureUser(member.user));
        this.isLoadingMembers = false;
      },
      error: (err) => {
        console.error('Error fetching members:', err);
        this.isLoadingMembers = false;
      }
    });

    if (this.canManageGroup()) {
      this.chatApiService.fetchBlockedMembers(this.activeChat.id).subscribe({
        next: (blocked) => this.blockedMembers = blocked,
        error: (err) => console.error('Error fetching blocked members:', err)
      });
    }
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

  getUserName(userId: number): string {
    return this.identityService.getUserName(userId);
  }

  confirmModalState = {
    show: false,
    title: '',
    message: '',
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    confirmBtnColor: '#ef4444',
    iconType: 'warning' as 'warning' | 'info',
    iconBgColor: '#fef2f2',
    confirmAction: null as (() => void) | null
  };

  openConfirmModal(title: string, message: string, confirmText: string, cancelText: string, action: () => void, color: string = '#ef4444', iconType: 'warning' | 'info' = 'warning', bg: string = '#fef2f2'): void {
    this.confirmModalState = {
      show: true,
      title,
      message,
      confirmText,
      cancelText,
      confirmBtnColor: color,
      iconType: iconType,
      iconBgColor: bg,
      confirmAction: action
    };
  }

  closeConfirmModal(): void {
    this.confirmModalState.show = false;
    this.confirmModalState.confirmAction = null;
  }

  onConfirmModalSubmit(): void {
    if (this.confirmModalState.confirmAction) {
      this.confirmModalState.confirmAction();
    }
    this.closeConfirmModal();
  }

  promoteMember(member: any): void {
    const title = this.transloco.translate('chats.messages.promote');
    const msg = this.transloco.translate('chats.messages.confirmPromote', { name: this.getUserName(member.user) });
    this.openConfirmModal(
      title,
      msg,
      this.transloco.translate('chats.messages.promote'),
      this.transloco.translate('chats.cancel'),
      () => {
        this.adminService.promoteToAdmin(this.activeChat.id, member.user).subscribe({
          next: () => this.loadGroupData(),
          error: (err) => alert(this.transloco.translate('chats.messages.errorPromote'))
        });
      },
      '#059669',
      'info',
      '#ecfdf5'
    );
  }

  demoteMember(member: any): void {
    const title = this.transloco.translate('chats.messages.demote');
    const msg = this.transloco.translate('chats.messages.confirmDemote', { name: this.getUserName(member.user) });
    this.openConfirmModal(
      title,
      msg,
      this.transloco.translate('chats.messages.demote'),
      this.transloco.translate('chats.cancel'),
      () => {
        this.adminService.demoteAdmin(this.activeChat.id, member.user).subscribe({
          next: () => this.loadGroupData(),
          error: (err) => alert(this.transloco.translate('chats.messages.errorDemote'))
        });
      },
      '#ef4444',
      'warning',
      '#fef2f2'
    );
  }

  blockUser(userId: number): void {
    const title = this.transloco.translate('chats.messages.blockMemberTitle');
    const msg = this.transloco.translate('chats.messages.confirmBlockGroupMember');
    this.openConfirmModal(
      title,
      msg,
      this.transloco.translate('chats.messages.blockMemberTitle'),
      this.transloco.translate('chats.cancel'),
      () => {
        this.chatApiService.blockGroupMember(this.activeChat.id, userId).subscribe({
          next: () => this.loadGroupData(),
          error: (err) => {
            const errorMsg = err.error?.error || err.error?.detail || err.error?.message || 'Unknown error';
            alert(this.transloco.translate('chats.messages.errorBlockPrefix') + errorMsg);
          }
        });
      },
      '#ef4444',
      'warning',
      '#fef2f2'
    );
  }

  unblockUser(userId: number): void {
    this.chatApiService.unblockGroupMember(this.activeChat.id, userId).subscribe({
      next: () => this.loadGroupData(),
      error: (err) => alert(this.transloco.translate('chats.messages.errorUnblockAlert'))
    });
  }

  leaveGroup(): void {
    if (!this.currentUser?.id || !this.activeChat?.id || this.isLeavingGroup) return;

    this.openConfirmModal(
      'Leave Group',
      'Are you sure you want to leave this group?',
      'Leave Group',
      this.transloco.translate('chats.cancel'),
      () => {
        this.isLeavingGroup = true;
        this.chatApiService.leaveGroup(this.activeChat.id).subscribe({
          next: () => {
            this.groupMembers = this.groupMembers.filter(member => member.user !== this.currentUser.id);
            this.hasLeftGroup = true;
            this.isLeavingGroup = false;
          },
          error: (err) => {
            console.error('Error leaving group:', err);
            this.isLeavingGroup = false;
            const errorMsg = err.error?.error || err.error?.detail || 'Failed to leave group.';
            alert(errorMsg);
          }
        });
      },
      '#ef4444',
      'warning',
      '#fef2f2'
    );
  }
}
