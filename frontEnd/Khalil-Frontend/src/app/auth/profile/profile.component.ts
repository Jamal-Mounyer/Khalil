import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, FormGroup, Validators, AbstractControl, ValidationErrors } from '@angular/forms';
import { Router } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AuthService } from '../../services/auth.service';
import { ThemeService } from '../../services/theme.service';
import { ToastNotificationComponent } from '../../shared/toast-notification/toast-notification.component';
import { applyDocumentLangDir, translocoLangFromProfileSetting } from '../../i18n/profile-language';

import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, ToastNotificationComponent, TranslocoModule, ConfirmModalComponent],
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {
  profileForm!: FormGroup;
  isLoading = true;
  isSaving = false;
  isDeleting = false;
  toastMessage = '';
  showToast = false;
  showDeleteConfirmModal = false;
  
  selectedFile: File | null = null;
  imagePreview: string | null = null;
  currentSettings: any = null;
  formInitialState: any = null;

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private themeService: ThemeService,
    private router: Router,
    private transloco: TranslocoService,
  ) {
    this.createForm();
  }

  dateOfBirthValidator(control: AbstractControl): ValidationErrors | null {
    if (!control.value) {
      return null;
    }

    const dob = new Date(control.value);
    const today = new Date();
    
    const todayReset = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    const dobReset = new Date(dob.getFullYear(), dob.getMonth(), dob.getDate());
    if (dobReset > todayReset) {
      return { futureDate: true };
    }

    let age = today.getFullYear() - dob.getFullYear();
    const monthDiff = today.getMonth() - dob.getMonth();
    
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < dob.getDate())) {
      age--;
    }
    if (age < 10) {
      return { minAge: { requiredAge: 10, actualAge: age } };
    }
    if (age > 130) {
      return { maxAge: { maxAge: 130, actualAge: age } };
    }

    return null;
  }

  ngOnInit(): void {
    this.loadProfile();
  }

  createForm() {
    this.profileForm = this.fb.group({
      email: [{ value: '', disabled: true }],
      username: [{ value: '', disabled: true }],
      first_name: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      mid_name: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      last_name: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      gender: ['', Validators.required],
      dob: ['', [Validators.required, this.dateOfBirthValidator.bind(this)]],
      phone_number: ['', [
        Validators.required,
        Validators.pattern('^\\+?[0-9]{9,15}$')
      ]],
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
        this.displayToast(this.transloco.translate('profile.toast.loadFailed'));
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
        this.formInitialState = this.profileForm.value;
        this.profileForm.markAsPristine();
        this.profileForm.markAsUntouched();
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
      this.profileForm.markAsDirty();
      const reader = new FileReader();
      reader.onload = () => {
        this.imagePreview = reader.result as string;
      };
      reader.readAsDataURL(file);
    }
  }

  isFormChanged(): boolean {
    return this.profileForm.dirty || this.selectedFile !== null;
  }

  canSave(): boolean {
    return this.profileForm.valid && this.isFormChanged();
  }

  onSubmit() {
    if (this.profileForm.invalid) {
      this.displayToast(this.transloco.translate('profile.toast.validation'));
      return;
    }

    this.isSaving = true;
    const formValue = this.profileForm.getRawValue();
    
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

    this.authService.updateProfile(profileData).subscribe({
      next: (profileRes) => {
        this.authService.updateSettings(settingsData).subscribe({
          next: (settingsRes) => {
            this.themeService.setTheme(settingsRes.theme);
            const lang = translocoLangFromProfileSetting(settingsRes.language);
            this.transloco.setActiveLang(lang);
            applyDocumentLangDir(lang);
            this.displayToast(this.transloco.translate('profile.toast.saveSuccess'));
            this.isSaving = false;
            this.profileForm.patchValue(profileRes);
            this.currentSettings = settingsRes;
            if (settingsRes.profile_image) {
              this.imagePreview = settingsRes.profile_image;
            }
            this.formInitialState = this.profileForm.value;
            this.profileForm.markAsPristine();
            this.selectedFile = null;
          },
          error: (err) => {
            this.displayToast(this.transloco.translate('profile.toast.settingsPartialFail'));
            this.isSaving = false;
          }
        });
      },
      error: (err) => {
        this.displayToast(this.transloco.translate('profile.toast.profileUpdateFailed'));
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

  onDeleteAccount() {
    this.showDeleteConfirmModal = true;
  }

  confirmDeleteAccount() {
    this.showDeleteConfirmModal = false;
    this.isDeleting = true;
    this.authService.deleteAccount().subscribe({
      next: () => {
        this.authService.logout().subscribe({
          next: () => this.router.navigate(['/']),
          error: () => this.router.navigate(['/'])
        });
      },
      error: (err) => {
        this.displayToast(this.transloco.translate('profile.toast.deleteFailed'));
        this.isDeleting = false;
      }
    });
  }

  cancelDeleteAccount() {
    this.showDeleteConfirmModal = false;
  }
}
