import { Component, EventEmitter, Input, Output, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';
import { LearningContentService } from '../../services/learning-content.service';
import { Router } from '@angular/router';
import { ChatService } from '../../services/chat.service';
import { ChatApiService } from '../../services/chat-api.service';
import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-course-card',
  standalone: true,
  imports: [CommonModule, TranslocoModule, ConfirmModalComponent],
  templateUrl: './course-card.component.html',
  styleUrl: './course-card.component.css'
})
export class CourseCardComponent implements OnInit {
  @Input() course!: any;
  @Input() activeTab: 'explore' | 'enrolled' = 'explore';
  @Input() progressPercentage?: number;

  @Output() enroll = new EventEmitter<number>();
  @Output() unenroll = new EventEmitter<number>();
  @Output() startLearning = new EventEmitter<number>();

  chatGroups: any[] = [];
  showJoinModal: boolean = false;
  selectedGroup: any = null;

  constructor(
    private learningContentService: LearningContentService,
    private chatService: ChatService,
    private chatApiService: ChatApiService,
    private router: Router
  ) {}

  ngOnInit() {
    if (this.course?.id) {
      this.learningContentService.getCourseChatGroups(this.course.id).subscribe({
        next: (groups) => {
          this.chatGroups = groups;
        },
        error: (err) => {
          console.error('Error fetching course chat groups:', err);
        }
      });
    }
  }

  onCardClick() {
    if (this.activeTab === 'enrolled' && this.course?.id) {
      this.startLearning.emit(this.course.id);
    }
  }

  onEnroll(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.enroll.emit(this.course.id);
    }
  }

  onStart(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.startLearning.emit(this.course.id);
    }
  }

  onUnenroll(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.unenroll.emit(this.course.id);
    }
  }

  onChatGroupClick(group: any, event: Event) {
    event.stopPropagation();
    this.selectedGroup = group;
    this.showJoinModal = true;
  }

  confirmJoinGroup() {
    if (!this.selectedGroup) return;
    const group = this.selectedGroup;
    this.chatApiService.joinGroup(group.chat).subscribe({
      next: () => {
        this.chatService.joinGroupLocally(group.chat);
        this.showJoinModal = false;
        this.selectedGroup = null;
        this.router.navigate(['/chats']);
      },
      error: (err) => {
        console.error('Error joining group chat:', err);
        this.showJoinModal = false;
        this.selectedGroup = null;
        this.router.navigate(['/chats']);
      }
    });
  }

  cancelJoinGroup() {
    this.showJoinModal = false;
    this.selectedGroup = null;
  }

  getCourseThumbnail(): string {
    if (!this.course?.thumbnail_url) {
      return '/Khalil_logo.png';
    }
    if (this.course.thumbnail_url.startsWith('http') || this.course.thumbnail_url.startsWith('data:')) {
      return this.course.thumbnail_url;
    }
    if (this.course.thumbnail_url.startsWith('/')) {
      return `http://127.0.0.1:8000${this.course.thumbnail_url}`;
    }
    return `http://127.0.0.1:8000/${this.course.thumbnail_url}`;
  }
}
