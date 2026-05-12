import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../../services/auth.service';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './users.component.html',
  styleUrl: './users.component.css'
})
export class UsersComponent implements OnInit {
  users: any[] = [];
  selectedUser: any = null;
  isLoading = true;
  error: string | null = null;
  successMessage: string | null = null;

  constructor(private authService: AuthService) {}

  ngOnInit(): void {
    this.fetchUsers();
  }

  fetchUsers(): void {
    this.isLoading = true;
    this.authService.getAllUsers().subscribe({
      next: (data) => {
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
        // If already in contacts, backend might return 400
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
