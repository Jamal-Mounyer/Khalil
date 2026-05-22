import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';
import { AuthService } from './auth.service';

@Injectable({
  providedIn: 'root'
})
export class IdentityService {
  private userMapSubject = new BehaviorSubject<Map<number, any>>(new Map());
  private loadingUserIds = new Set<number>();
  public userMap$ = this.userMapSubject.asObservable();

  constructor(private authService: AuthService) { }

  public fetchAllUsers(): void {
    this.authService.getAllUsers().subscribe({
      next: (users) => {
        const newMap = new Map();
        users.forEach(u => newMap.set(u.id, u));
        this.userMapSubject.next(newMap);
        this.loadingUserIds.clear();
      },
      error: (err) => console.error('Error fetching users for identity resolution:', err)
    });
  }

  public ensureUser(userId: number): void {
    if (!userId || this.userMapSubject.value.has(userId) || this.loadingUserIds.has(userId)) {
      return;
    }

    this.loadingUserIds.add(userId);
    this.authService.getUserById(userId).subscribe({
      next: (user) => {
        const newMap = new Map(this.userMapSubject.value);
        newMap.set(userId, user);
        this.userMapSubject.next(newMap);
        this.loadingUserIds.delete(userId);
      },
      error: () => {
        this.loadingUserIds.delete(userId);
      }
    });
  }

  public hasUser(userId: number): boolean {
    const has = this.userMapSubject.value.has(userId);
    if (!has) {
      this.ensureUser(userId);
    }
    return has;
  }

  public getUserName(userId: number): string {
    const user = this.userMapSubject.value.get(userId);
    if (!user) {
      this.ensureUser(userId);
      return `User ${userId}`;
    }
    return user.username || `User ${userId}`;
  }

  public getAvatarUrl(name: string): string {
    return `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=014d33&color=fff`;
  }

  public getUserAvatar(userId: number): string {
    const user = this.userMapSubject.value.get(userId);
    if (!user) {
      this.ensureUser(userId);
      return this.getAvatarUrl(this.getUserName(userId));
    }
    const imageUrl = user.profile_image_url || user.profile_image;
    if (imageUrl) {
      if (imageUrl.startsWith('http')) return imageUrl;
      return `http://127.0.0.1:8000${imageUrl}`;
    }
    return this.getAvatarUrl(this.getUserName(userId));
  }

  public getGroupAvatarUrl(name: string): string {
    return `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=c19a4e&color=fff&bold=true`;
  }
}
