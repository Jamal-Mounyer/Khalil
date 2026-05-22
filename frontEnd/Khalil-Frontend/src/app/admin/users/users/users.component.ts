import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../../services/auth.service';
import { ChatApiService } from '../../../services/chat-api.service';
import { Subject, of } from 'rxjs';
import { debounceTime, distinctUntilChanged, switchMap } from 'rxjs/operators';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './users.component.html',
  styleUrl: './users.component.css'
})
export class UsersComponent implements OnInit {
  users: any[] = [];
  allUsers: any[] = [];
  selectedUser: any = null;
  isLoading = true;
  error: string | null = null;
  successMessage: string | null = null;
  searchQuery = '';
  private searchSubject = new Subject<string>();

  constructor(
    private authService: AuthService,
    private chatApiService: ChatApiService
  ) {}

  ngOnInit(): void {
    this.setupSearch();
    this.fetchUsers();
  }

  fetchUsers(): void {
    this.isLoading = true;
    this.authService.getAllUsers().subscribe({
      next: (data) => {
        this.allUsers = data;
        this.users = data;
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error fetching users:', err);
        this.error = 'Failed to load users. Make sure you have admin permissions.';
        this.isLoading = false;
      }
    });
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
        return this.chatApiService.searchUsers(trimmedQuery);
      })
    ).subscribe({
      next: (results) => {
        if (results === null) {
          this.users = this.allUsers;
          return;
        }

        const userMap = new Map(this.allUsers.map(user => [user.id, user]));
        this.users = results
          .map(result => userMap.get(result.id) || result)
          .sort((a, b) => a.id - b.id);
      },
      error: (err) => {
        console.error('Error searching users:', err);
        this.error = 'Failed to search users.';
        this.users = this.allUsers;
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  onSearchChange(): void {
    this.searchSubject.next(this.searchQuery);
  }

  viewUserDetails(id: number): void {
    this.authService.getUserById(id).subscribe({
      next: (user) => {
        this.selectedUser = user;
      },
      error: (err) => {
        console.error('Error fetching user details:', err);
      }
    });
  }

  closeDetails(): void {
    this.selectedUser = null;
  }

  addUserToContacts(userId: number): void {
    this.authService.addToContactList(userId).subscribe({
      next: () => {
        this.successMessage = 'User added to contacts and private chat created!';
        setTimeout(() => this.successMessage = null, 3000);
      },
      error: (err) => {
        console.error('Error adding user to contacts:', err);
        this.error = err.error?.non_field_errors?.[0] || 'Already in contacts or failed to add.';
        setTimeout(() => this.error = null, 3000);
      }
    });
  }

  getRoleName(role: string): string {
    const roles: { [key: string]: string } = {
      'au': 'Admin',
      'cu': 'Certified User',
      'nu': 'Normal User'
    };
    return roles[role] || role;
  }
}
