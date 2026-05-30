import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { AdminService } from '../../services/admin.service';
import { ChatApiService } from '../../services/chat-api.service';
import { IdentityService } from '../../services/identity.service';
import { Subject, of } from 'rxjs';
import { debounceTime, distinctUntilChanged, switchMap } from 'rxjs/operators';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-chat-admin',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  templateUrl: './chat-admin.component.html',
  styleUrl: './chat-admin.component.css'
})
export class ChatAdminComponent implements OnInit {
  groups: GroupChat[] = [];
  allGroups: GroupChat[] = [];
  isLoading = true;
  error: string | null = null;
  successMessage: string | null = null;
  searchQuery = '';
  private searchSubject = new Subject<string>();

  editingGroupId: number | null = null;
  editName: string = '';

  showCreateForm = false;
  newGroupName = '';

  showMembersModal = false;
  showOnlyAdmins = false;
  selectedMembers: any[] = [];
  currentGroup: GroupChat | null = null;
  loadingMembers = false;

  showSettingsModal = false;
  currentSettings: any = null;
  savingSettings = false;
  currentSettingsGroup: GroupChat | null = null;

  currentUser: any = null;
  adminGroupIds = new Set<number>();

  confirmModalState = {
    show: false,
    title: '',
    message: '',
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    confirmAction: null as (() => void) | null
  };

  constructor(
    private chatService: ChatService,
    private authService: AuthService,
    private adminService: AdminService,
    private chatApiService: ChatApiService,
    public identityService: IdentityService
  ) { }

  ngOnInit(): void {
    this.setupSearch();
    this.identityService.fetchAllUsers();
    
    this.authService.getProfile().subscribe({
      next: (user) => {
        this.currentUser = user;
        this.loadGroups();
      },
      error: (err) => {
        console.error('Error fetching current user profile:', err);
        this.loadGroups();
      }
    });
  }

  loadGroups(): void {
    this.isLoading = true;
    this.chatApiService.fetchGroupList().subscribe({
      next: (data: GroupChat[]) => {
        this.allGroups = data.sort((a, b) => a.id - b.id);
        this.groups = this.allGroups;
        this.isLoading = false;
        this.fetchAdminsForGroups();
      },
      error: (err: any) => {
        console.error('Error loading groups:', err);
        this.error = 'Failed to load group chats.';
        this.isLoading = false;
      }
    });
  }

  fetchAdminsForGroups(): void {
    if (!this.currentUser) return;
    this.adminGroupIds.clear();

    this.groups.forEach(group => {
      this.adminService.getGroupAdmins(group.id).subscribe({
        next: (admins) => {
          const isAdmin = admins.some(admin => admin.user === this.currentUser.id);
          if (isAdmin) {
            this.adminGroupIds.add(group.id);
          }
        },
        error: (err) => console.error(`Error loading admins for group ${group.id}:`, err)
      });
    });
  }

  isGroupAdminOrOwner(group: GroupChat): boolean {
    if (!this.currentUser) return false;
    if (group.created_by === this.currentUser.id) return true;
    return this.adminGroupIds.has(group.id);
  }

  private setupSearch(): void {
    this.searchSubject.pipe(
      debounceTime(300),
      distinctUntilChanged(),
      switchMap(query => {
        const trimmedQuery = query.trim();
        if (!trimmedQuery) {
          return of(null);
        }
        return this.chatApiService.searchGroups(trimmedQuery);
      })
    ).subscribe({
      next: (results) => {
        if (results === null) {
          this.groups = this.allGroups;
          return;
        }

        this.groups = results.sort((a, b) => a.id - b.id);
      },
      error: (err) => {
        console.error('Error searching groups:', err);
        this.error = 'Failed to search group chats.';
        this.groups = this.allGroups;
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  onSearchChange(): void {
    this.searchSubject.next(this.searchQuery);
  }

  private refreshGroups(): void {
    if (this.searchQuery.trim()) {
      this.onSearchChange();
      return;
    }

    this.loadGroups();
  }

  createGroup(): void {
    if (!this.newGroupName.trim()) return;

    this.adminService.createGroupChat(this.newGroupName).subscribe({
      next: () => {
        this.successMessage = 'New group created successfully!';
        this.newGroupName = '';
        this.showCreateForm = false;
        this.refreshGroups();
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error creating group:', err);
        this.error = 'Failed to create group. Name might already be taken.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  openConfirmModal(title: string, message: string, confirmText: string, cancelText: string, action: () => void): void {
    this.confirmModalState = {
      show: true,
      title,
      message,
      confirmText,
      cancelText,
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

  deleteGroup(id: number): void {
    const group = this.groups.find(g => g.id === id);
    if (!group || !this.isGroupAdminOrOwner(group)) return;

    this.openConfirmModal(
      'Delete Group',
      'Are you sure you want to delete this group? This will remove all messages.',
      'Delete',
      'Cancel',
      () => {
        this.adminService.deleteGroupChat(id).subscribe({
          next: () => {
            this.successMessage = 'Group deleted successfully.';
            this.refreshGroups();
            setTimeout(() => this.successMessage = null, 3000);
          },
          error: (err) => {
            console.error('Error deleting group:', err);
            this.error = 'Failed to delete group.';
            setTimeout(() => this.error = null, 3000);
          }
        });
      }
    );
  }

  startEdit(group: GroupChat): void {
    if (!this.isGroupAdminOrOwner(group)) return;
    this.editingGroupId = group.id;
    this.editName = group.group_name;
  }

  cancelEdit(): void {
    this.editingGroupId = null;
    this.editName = '';
  }

  saveName(id: number): void {
    if (!this.editName.trim()) return;
    const group = this.groups.find(g => g.id === id);
    if (!group || !this.isGroupAdminOrOwner(group)) return;

    this.adminService.updateGroupChatName(id, this.editName).subscribe({
      next: () => {
        this.successMessage = 'Group name updated.';
        this.editingGroupId = null;
        this.refreshGroups();
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error updating group name:', err);
        this.error = 'Failed to update group name.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  viewParticipants(group: GroupChat): void {
    this.currentGroup = group;
    this.showMembersModal = true;
    this.showOnlyAdmins = false;
    this.loadingMembers = true;
    this.selectedMembers = [];
    this.error = null;

    this.chatApiService.joinGroup(group.id).subscribe({
      next: () => {
        this.chatService.joinGroupLocally(group.id);
        this.fetchMembersList(group.id);
      },
      error: (joinErr: any) => {
        this.fetchMembersList(group.id);
      }
    });
  }

  toggleAdminsFilter(): void {
    if (!this.currentGroup) return;
    this.showOnlyAdmins = !this.showOnlyAdmins;
    this.fetchMembersList(this.currentGroup.id);
  }

  private fetchMembersList(groupId: number): void {
    this.loadingMembers = true;
    const fetchObservable = this.showOnlyAdmins
      ? this.adminService.getGroupAdmins(groupId)
      : this.adminService.getGroupMembers(groupId);

    fetchObservable.subscribe({
      next: (members) => {
        this.selectedMembers = members
          .filter(m => m.chat === groupId)
          .sort((a, b) => a.user - b.user);
        this.loadingMembers = false;
      },
      error: (err) => {
        console.error('Final member fetch failed:', err);
        this.error = err.status === 403
          ? 'Access denied. You do not have permission to view members of this closed community.'
          : 'Failed to load participants list.';
        this.loadingMembers = false;
      }
    });
  }

  demoteAdmin(member: any): void {
    if (!this.currentGroup) return;
    this.openConfirmModal(
      'Demote Admin',
      `Are you sure you want to demote ${this.getUserInfo(member.user).username} from Admin to Member?`,
      'Demote',
      'Cancel',
      () => {
        this.adminService.demoteAdmin(this.currentGroup!.id, member.user).subscribe({
          next: () => {
            this.successMessage = 'Admin successfully demoted to member.';
            this.fetchMembersList(this.currentGroup!.id);
            setTimeout(() => this.successMessage = null, 3000);
          },
          error: (err) => {
            console.error('Error demoting admin:', err);
            this.error = 'Failed to demote admin.';
            setTimeout(() => this.error = null, 3000);
          }
        });
      }
    );
  }

  promoteToAdmin(member: any): void {
    this.adminService.promoteToAdmin(this.currentGroup!.id, member.user).subscribe({
      next: () => {
        this.successMessage = 'Member successfully promoted to admin.';
        this.fetchMembersList(this.currentGroup!.id);
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error promoting member:', err);
        this.error = 'Failed to promote member.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  closeMembersModal(): void {
    this.showMembersModal = false;
    this.selectedMembers = [];
    this.currentGroup = null;
  }

  getUserInfo(userId: number): any {
    const userMap = (this.identityService as any).userMapSubject?.value || new Map();
    return userMap.get(userId) || { username: 'Unknown', email: 'N/A' };
  }

  openSettings(group: GroupChat): void {
    if (!this.isGroupAdminOrOwner(group)) return;
    this.currentSettingsGroup = group;
    this.showSettingsModal = true;
    this.currentSettings = null;

    this.adminService.getGroupSettings(group.id).subscribe({
      next: (settings) => {
        this.currentSettings = settings;
      },
      error: (err) => {
        console.error('Error loading settings:', err);
        this.error = 'Failed to load group settings.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  saveSettings(): void {
    if (!this.currentSettingsGroup || !this.currentSettings) return;

    this.savingSettings = true;
    const updateData = {
      is_closed_enroll: this.currentSettings.is_closed_enroll,
      is_only_admins_chat: this.currentSettings.is_only_admins_chat
    };

    this.adminService.updateGroupSettings(this.currentSettingsGroup.id, updateData).subscribe({
      next: () => {
        this.successMessage = 'Settings updated successfully.';
        this.showSettingsModal = false;
        this.savingSettings = false;
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error saving settings:', err);
        this.error = 'Failed to save settings.';
        this.savingSettings = false;
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  closeSettingsModal(): void {
    this.showSettingsModal = false;
    this.currentSettings = null;
    this.currentSettingsGroup = null;
  }
}
