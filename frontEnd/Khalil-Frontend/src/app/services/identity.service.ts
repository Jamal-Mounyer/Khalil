import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';
import { AuthService } from './auth.service';

@Injectable({
  providedIn: 'root'
})
export class IdentityService {
  private userMapSubject = new BehaviorSubject<Map<number, any>>(new Map());
  public userMap$ = this.userMapSubject.asObservable();

  constructor(private authService: AuthService) { }

  public fetchAllUsers(): void {
    this.authService.getAllUsers().subscribe({
      next: (users) => {
        const newMap = new Map();
        users.forEach(u => newMap.set(u.id, u));
        this.userMapSubject.next(newMap);
      },
      error: (err) => console.error('Error fetching users for identity resolution:', err)
    });
  }

  public getUserName(userId: number): string {
    const user = this.userMapSubject.value.get(userId);
    if (user) {
      if (user.first_name && user.last_name) return `${user.first_name} ${user.last_name}`;
      return user.username || `User ${userId}`;
    }
    return `User ${userId}`;
  }

  public getAvatarUrl(name: string): string {
    return `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=014d33&color=fff`;
  }

  public getUserAvatar(userId: number): string {
    const user = this.userMapSubject.value.get(userId);
    if (user && user.profile_image) {
      if (user.profile_image.startsWith('http')) return user.profile_image;
      return `http://127.0.0.1:8000${user.profile_image}`;
    }
    return this.getAvatarUrl(this.getUserName(userId));
  }

  public getGroupAvatarUrl(name: string): string {
    return `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=c19a4e&color=fff&bold=true`;
  }
}
