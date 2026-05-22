import { Component, Input, OnInit, OnChanges, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { ChatApiService } from '../../services/chat-api.service';
import { AdminService } from '../../services/admin.service';
import { IdentityService } from '../../services/identity.service';

@Component({
  selector: 'app-partcipents',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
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

  promoteMember(member: any): void {
    if (!confirm(this.transloco.translate('chats.messages.confirmPromote', { name: this.getUserName(member.user) }))) return;
    this.adminService.promoteToAdmin(this.activeChat.id, member.user).subscribe({
      next: () => this.loadGroupData(),
      error: (err) => alert(this.transloco.translate('chats.messages.errorPromote'))
    });
  }

  demoteMember(member: any): void {
    if (!confirm(this.transloco.translate('chats.messages.confirmDemote', { name: this.getUserName(member.user) }))) return;
    this.adminService.demoteAdmin(this.activeChat.id, member.user).subscribe({
      next: () => this.loadGroupData(),
      error: (err) => alert(this.transloco.translate('chats.messages.errorDemote'))
    });
  }

  blockUser(userId: number): void {
    if (!confirm(this.transloco.translate('chats.messages.confirmBlockGroupMember'))) return;
    this.chatApiService.blockGroupMember(this.activeChat.id, userId).subscribe({
      next: () => this.loadGroupData(),
      error: (err) => {
        const errorMsg = err.error?.error || err.error?.detail || err.error?.message || 'Unknown error';
        alert(this.transloco.translate('chats.messages.errorBlockPrefix') + errorMsg);
      }
    });
  }

  unblockUser(userId: number): void {
    this.chatApiService.unblockGroupMember(this.activeChat.id, userId).subscribe({
      next: () => this.loadGroupData(),
      error: (err) => alert(this.transloco.translate('chats.messages.errorUnblockAlert'))
    });
  }

  leaveGroup(): void {
    if (!this.currentUser?.id || !this.activeChat?.id || this.isLeavingGroup) return;
    if (!confirm('Are you sure you want to leave this group?')) return;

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
  }
}
