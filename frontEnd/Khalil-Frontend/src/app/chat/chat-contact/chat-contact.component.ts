import { Component, OnInit, Output, EventEmitter, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, Chat, GroupChat } from '../../services/chat.service';
import { AuthService } from '../../services/auth.service';
import { ChatApiService } from '../../services/chat-api.service';
import { IdentityService } from '../../services/identity.service';
import { Observable, combineLatest, map } from 'rxjs';

@Component({
  selector: 'app-chat-contact',
  standalone: true,
  imports: [CommonModule, FormsModule],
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

  constructor(
    private chatService: ChatService, 
    private authService: AuthService,
    private chatApiService: ChatApiService,
    private identityService: IdentityService
  ) {
    this.chats$ = this.chatService.chats$;
    this.groups$ = this.chatService.groups$;
    this.joinedGroupIds$ = this.chatService.joinedGroupIds$;

    this.joinedGroups$ = combineLatest([this.groups$, this.joinedGroupIds$]).pipe(
      map(([allGroups, joinedIds]) => allGroups.filter(g => joinedIds.includes(g.id)))
    );

    this.exploreGroups$ = combineLatest([this.groups$, this.joinedGroupIds$]).pipe(
      map(([allGroups, joinedIds]) => allGroups.filter(g => 
        !joinedIds.includes(g.id) && 
        !g.is_closed_enroll && 
        !g.is_only_admins_chat
      ))
    );
  }

  ngOnInit(): void {
    this.authService.getProfile().subscribe(user => {
      this.currentUser = user;
    });

    this.identityService.fetchAllUsers();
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
        alert('Could not join the group. Please try again later.');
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
    if (!this.currentUser) return `Chat ${chat.id}`;
    const otherId = chat.first_side === this.currentUser.id ? chat.second_side : chat.first_side;
    return this.identityService.getUserName(otherId);
  }

  setTab(tab: 'dm' | 'groups' | 'explore'): void {
    this.activeTab = tab;
  }
}
