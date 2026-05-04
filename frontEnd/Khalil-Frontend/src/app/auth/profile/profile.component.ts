import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, FormGroup, Validators } from '@angular/forms';
import { AuthService } from '../../services/auth.service';
import { ThemeService } from '../../services/theme.service';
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
  
  selectedFile: File | null = null;
  imagePreview: string | null = null;
  currentSettings: any = null;

  constructor(
    private fb: FormBuilder, 
    private authService: AuthService,
    private themeService: ThemeService
  ) {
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
      phone_number: ['', [Validators.required, Validators.pattern('^[0-9+\\s\\-()]*$')]],
      theme: ['white theme'],
      language: ['English']
    });
  }

  loadProfile() {
    this.isLoading = true;
    this.authService.getProfile().subscribe({
      next: (data) => {
        this.profileForm.patchValue(data);
        this.loadSettings();
      },
      error: (err) => {
        this.displayToast('Failed to load profile data');
        this.isLoading = false;
      }
    });
  }

  loadSettings() {
    this.authService.getSettings().subscribe({
      next: (settings) => {
        this.currentSettings = settings;
        this.profileForm.patchValue({
          theme: settings.theme,
          language: settings.language
        });
        if (settings.profile_image) {
          this.imagePreview = settings.profile_image;
        }
        this.isLoading = false;
      },
      error: (err) => {
        console.error('Error loading settings:', err);
        this.isLoading = false;
      }
    });
  }

  onFileSelected(event: any) {
    const file = event.target.files[0];
    if (file) {
      this.selectedFile = file;
      const reader = new FileReader();
      reader.onload = () => {
        this.imagePreview = reader.result as string;
      };
      reader.readAsDataURL(file);
    }
  }

  onSubmit() {
    if (this.profileForm.invalid) {
      this.displayToast('Please fill out all required fields correctly.');
      return;
    }

    this.isSaving = true;
    const formValue = this.profileForm.getRawValue();
    
    // Separate profile data from settings data
    const profileData = {
      first_name: formValue.first_name,
      mid_name: formValue.mid_name,
      last_name: formValue.last_name,
      gender: formValue.gender,
      dob: formValue.dob,
      phone_number: formValue.phone_number
    };

    const settingsData = new FormData();
    settingsData.append('theme', formValue.theme);
    settingsData.append('language', formValue.language);
    if (this.selectedFile) {
      settingsData.append('profile_image', this.selectedFile);
    }

    // Update profile and settings in parallel or sequence
    this.authService.updateProfile(profileData).subscribe({
      next: (profileRes) => {
        this.authService.updateSettings(settingsData).subscribe({
          next: (settingsRes) => {
            this.themeService.setTheme(settingsRes.theme); // Update global theme
            this.displayToast('Profile and settings updated successfully!');
            this.isSaving = false;
            this.profileForm.patchValue(profileRes);
            this.currentSettings = settingsRes;
            if (settingsRes.profile_image) {
              this.imagePreview = settingsRes.profile_image;
            }
          },
          error: (err) => {
            this.displayToast('Profile updated, but settings failed to save.');
            this.isSaving = false;
          }
        });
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
