import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, FormGroup, Validators } from '@angular/forms';
import { AuthService } from '../../services/auth.service';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, ToastNotificationComponent],
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {
  profileForm!: FormGroup;
  isLoading = true;
  isSaving = false;
  toastMessage = '';
  showToast = false;

  constructor(private fb: FormBuilder, private authService: AuthService) {
    this.createForm();
  }

  ngOnInit(): void {
    this.loadProfile();
  }

  createForm() {
    this.profileForm = this.fb.group({
      email: [{ value: '', disabled: true }],
      username: [{ value: '', disabled: true }],
      first_name: ['', Validators.required],
      mid_name: [''],
      last_name: ['', Validators.required],
      gender: ['', Validators.required],
      dob: ['', Validators.required],
      phone_number: ['', [Validators.required, Validators.pattern('^[0-9+\\s\\-()]*$')]]
    });
  }

  loadProfile() {
    this.isLoading = true;
    this.authService.getProfile().subscribe({
      next: (data) => {
        this.profileForm.patchValue(data);
        this.isLoading = false;
      },
      error: (err) => {
        this.displayToast('Failed to load profile data');
        this.isLoading = false;
      }
    });
  }

  onSubmit() {
    if (this.profileForm.invalid) {
      this.displayToast('Please fill out all required fields correctly.');
      return;
    }

    this.isSaving = true;
    const updatedData = this.profileForm.getRawValue();

    this.authService.updateProfile(updatedData).subscribe({
      next: (res) => {
        this.displayToast('Profile updated successfully!');
        this.isSaving = false;
        this.profileForm.patchValue(res);
      },
      error: (err) => {
        this.displayToast('Failed to update profile. Please try again.');
        this.isSaving = false;
      }
    });
  }

  displayToast(message: string) {
    this.toastMessage = message;
    this.showToast = true;
    setTimeout(() => {
      this.showToast = false;
    }, 3000);
  }
}
