import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService, GroupChat } from '../../services/chat.service';

@Component({
  selector: 'app-chat-admin',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat-admin.component.html',
  styleUrl: './chat-admin.component.css'
})
export class ChatAdminComponent implements OnInit {
  groups: GroupChat[] = [];
  isLoading = true;
  error: string | null = null;
  successMessage: string | null = null;
  
  editingGroupId: number | null = null;
  editName: string = '';
  
  showCreateForm = false;
  newGroupName = '';

  constructor(private chatService: ChatService) {}

  ngOnInit(): void {
    this.loadGroups();
  }

  loadGroups(): void {
    this.isLoading = true;
    this.chatService.fetchGroupList().subscribe({
      next: (data) => {
        this.groups = data;
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error loading groups:', err);
        this.error = 'Failed to load group chats.';
        this.isLoading = false;
      }
    });
  }

  createGroup(): void {
    if (!this.newGroupName.trim()) return;
    
    this.chatService.createGroupChat(this.newGroupName).subscribe({
      next: () => {
        this.successMessage = 'New group created successfully!';
        this.newGroupName = '';
        this.showCreateForm = false;
        this.loadGroups();
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error creating group:', err);
        this.error = 'Failed to create group. Name might already be taken.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  deleteGroup(id: number): void {
    if (confirm('Are you sure you want to delete this group? This will remove all messages.')) {
      this.chatService.deleteGroupChat(id).subscribe({
        next: () => {
          this.successMessage = 'Group deleted successfully.';
          this.loadGroups();
          setTimeout(() => this.successMessage = null, 3000);
        },
        error: (err) => {
          console.error('Error deleting group:', err);
          this.error = 'Failed to delete group.';
          setTimeout(() => this.error = null, 3000);
        }
      });
    }
  }

  startEdit(group: GroupChat): void {
    this.editingGroupId = group.id;
    this.editName = group.group_name;
  }

  cancelEdit(): void {
    this.editingGroupId = null;
    this.editName = '';
  }

  saveName(id: number): void {
    if (!this.editName.trim()) return;
    
    this.chatService.updateGroupChatName(id, this.editName).subscribe({
      next: () => {
        this.successMessage = 'Group name updated.';
        this.editingGroupId = null;
        this.loadGroups();
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error updating group name:', err);
        this.error = 'Failed to update group name.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }
}
