import { Component, OnInit, Output, EventEmitter, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { ChatService, Chat, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
import { IdentityService } from '../../services/identity.service';
import { LearningContentService } from '../../services/learning-content.service';
import { Observable, combineLatest, map } from 'rxjs';

@Component({
  selector: 'app-chat-contact',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
  templateUrl: './chat-contact.component.html',
  styleUrl: './chat-contact.component.css'
})
export class ChatContactComponent implements OnInit {
  @Input() activeChat: any = null;
  @Output() chatSelected = new EventEmitter<any>();
  @Output() openNewChat = new EventEmitter<void>();

  chats$: Observable<Chat[]>;
  groups$: Observable<GroupChat[]>;
  joinedGroups$: Observable<GroupChat[]>;
  exploreGroups$: Observable<GroupChat[]>;
  joinedGroupIds$: Observable<number[]>;
  currentUser: any = null;
  activeTab: 'dm' | 'groups' | 'explore' = 'dm';
  isJoining: boolean = false;
  showJoinModal: boolean = false;
  groupToJoin: GroupChat | null = null;

  showCreateGroupModal: boolean = false;
  courses: any[] = [];
  selectedCourseId: number | null = null;
  newGroupName: string = '';
  isCreating: boolean = false;

  errorMessage: string = '';
  showErrorModal: boolean = false;

  showBlocklistModal: boolean = false;
  blockedUsersList: any[] = [];
  isLoadingBlocklist: boolean = false;

  constructor(
    private chatService: ChatService,
    private authService: AuthService,
    private chatApiService: ChatApiService,
    public identityService: IdentityService,
    private learningContentService: LearningContentService,
    private transloco: TranslocoService,
  ) {
    this.groups$ = this.chatService.groups$;
    this.joinedGroupIds$ = this.chatService.joinedGroupIds$;

    this.chats$ = combineLatest([
      this.chatService.chats$,
      this.authService.getBlockList(),
      this.identityService.userMap$
    ]).pipe(
      map(([chats, blockList, _userMap]) => {
        const blockedIds = blockList.map(b => b.blocked_user_id);
        return chats.filter(chat => 
          !blockedIds.includes(chat.first_side) && !blockedIds.includes(chat.second_side)
        );
      })
    );

    this.joinedGroups$ = combineLatest([this.groups$, this.joinedGroupIds$]).pipe(
      map(([allGroups, joinedIds]) => allGroups.filter(g => joinedIds.includes(g.id)))
    );

    this.exploreGroups$ = combineLatest([this.groups$, this.joinedGroupIds$]).pipe(
      map(([allGroups, joinedIds]) => allGroups.filter(g =>
        !joinedIds.includes(g.id) &&
        !g.settings?.is_closed_enroll &&
        !g.settings?.is_only_admins_chat
      ))
    );
  }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });
  }

  selectChat(chat: any): void {
    this.chatSelected.emit(chat);
  }

  onGroupClick(group: GroupChat): void {
    this.chatService.joinedGroupIds$.subscribe(joinedIds => {
      const isMember = joinedIds.includes(group.id);

      if (isMember) {
        this.selectChat(group);
      } else {
        this.groupToJoin = group;
        this.showJoinModal = true;
      }
    }).unsubscribe();
  }

  confirmJoinAction(): void {
    if (!this.groupToJoin || this.isJoining) return;

    const group = this.groupToJoin;
    this.isJoining = true;
    this.chatApiService.joinGroup(group.id).subscribe({
      next: () => {
        this.isJoining = false;
        this.showJoinModal = false;
        this.groupToJoin = null;
        this.chatService.joinGroupLocally(group.id);
        this.setTab('groups');
        this.selectChat(group);
      },
      error: (err) => {
        this.isJoining = false;
        console.error('Join group error:', err);
        this.showError(this.transloco.translate('chats.errorJoinGroup'));
      }
    });
  }

  cancelJoin(): void {
    this.showJoinModal = false;
    this.groupToJoin = null;
  }

  isJoined(groupId: number): Observable<boolean> {
    return this.joinedGroupIds$.pipe(
      map(ids => ids.includes(groupId))
    );
  }

  openNewChatModal(): void {
    this.openNewChat.emit();
  }

  getDisplayName(chat: Chat): string {
    const otherId = this.getOtherUserId(chat);
    if (otherId === -1) return this.transloco.translate('chats.fallbackChatName', { id: String(chat.id) });
    this.identityService.ensureUser(otherId);
    return this.identityService.getUserName(otherId);
  }

  getOtherUserId(chat: Chat): number {
    if (!this.currentUser) return -1;
    return chat.first_side === this.currentUser.id ? chat.second_side : chat.first_side;
  }

  setTab(tab: 'dm' | 'groups' | 'explore'): void {
    this.activeTab = tab;
  }

  // Course Chat Group Creation
  openCreateGroupModal(): void {
    this.showCreateGroupModal = true;
    if (this.courses.length === 0) {
      this.learningContentService.getCourses().subscribe(courses => {
        this.courses = courses;
      });
    }
  }

  closeCreateGroupModal(): void {
    this.showCreateGroupModal = false;
    this.selectedCourseId = null;
    this.newGroupName = '';
  }

  createCourseGroup(): void {
    if (!this.selectedCourseId) {
      this.showError(this.transloco.translate('chats.errorSelectCourse'));
      return;
    }

    this.isCreating = true;
    this.learningContentService.createCourseChatGroup(this.selectedCourseId, this.newGroupName).subscribe({
      next: (response) => {
        alert(this.transloco.translate('chats.toastGroupCreated'));
        this.isCreating = false;
        this.closeCreateGroupModal();
        this.chatService.refreshChatLists();
      },
      error: (err) => {
        console.error('Error creating course group:', err);
        let msg = err.error?.error || this.transloco.translate('chats.errorCreateGroup');
        if (msg.toLowerCase().includes('already exists') || msg.toLowerCase().includes('unique')) {
           msg = this.transloco.translate('chats.errorGroupExists');
        }
        this.showError(msg);
        this.isCreating = false;
      }
    });
  }

  showError(msg: string): void {
    this.errorMessage = msg;
    this.showErrorModal = true;
  }

  closeErrorModal(): void {
    this.showErrorModal = false;
    this.errorMessage = '';
  }

  openBlocklistModal(): void {
    this.showBlocklistModal = true;
    this.fetchBlocklist();
  }

  closeBlocklistModal(): void {
    this.showBlocklistModal = false;
    this.blockedUsersList = [];
  }

  fetchBlocklist(): void {
    this.isLoadingBlocklist = true;
    this.authService.getBlockList().subscribe({
      next: (list) => {
        this.blockedUsersList = list;
        this.isLoadingBlocklist = false;
      },
      error: (err) => {
        console.error('Error fetching blocklist:', err);
        this.isLoadingBlocklist = false;
        this.showError(this.transloco.translate('chats.errorLoadBlocklist'));
      }
    });
  }

  unblockUser(blockedUserId: number): void {
    this.authService.unblockUser(blockedUserId).subscribe({
      next: () => {
        this.blockedUsersList = this.blockedUsersList.filter(u => u.blocked_user_id !== blockedUserId);
        this.chatService.refreshChatLists(); // Refresh chats just in case we need to update list
      },
      error: (err) => {
        console.error('Error unblocking user:', err);
        this.showError(this.transloco.translate('chats.errorUnblock'));
      }
    });
  }
}
