import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { Peer } from 'app/models/peer';
import { AccessRule, AccessRuleCreateRequest, RuleType } from 'app/models/rule';
import { RuleService } from 'app/services/rule.service';
import { NotificationService } from 'app/services/notification.service';

export interface RuleFormData {
  spaceId: number;
  peers: Peer[];
  rule?: AccessRule;
}

@Component({
  selector: 'app-rule-form-dialog',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatProgressSpinnerModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './rule-form-dialog.component.html',
  styleUrls: ['./rule-form-dialog.component.css']
})
export class RuleFormDialogComponent implements OnInit {
  private fb = inject(FormBuilder);
  private ruleService = inject(RuleService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isSubmitting = signal(false);
  readonly isEditMode = signal(false);

  readonly form = this.fb.nonNullable.group({
    rule_type: ['routing' as RuleType, [Validators.required]],
    src_peer_id: ['', [Validators.required]],
    dst_peer_id: ['', [Validators.required]],
    proto: ['tcp' as 'tcp' | 'udp', [Validators.required]],
    listen_port: [8080, [Validators.min(1), Validators.max(65535)]],
    port: [8080, [Validators.required, Validators.min(1), Validators.max(65535)]]
  });

  constructor(
    public dialogRef: MatDialogRef<RuleFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: RuleFormData
  ) {
    this.form.controls.rule_type.valueChanges.subscribe((type) => {
      if (type === 'service') {
        this.form.controls.src_peer_id.clearValidators();
        this.form.controls.src_peer_id.setValue('');
        this.form.controls.listen_port.setValidators([
          Validators.required,
          Validators.min(1),
          Validators.max(65535)
        ]);
      } else {
        this.form.controls.src_peer_id.setValidators([Validators.required]);
        this.form.controls.listen_port.setValidators([
          Validators.min(1),
          Validators.max(65535)
        ]);
      }
      this.form.controls.src_peer_id.updateValueAndValidity();
      this.form.controls.listen_port.updateValueAndValidity();
    });

    this.form.controls.src_peer_id.valueChanges.subscribe((srcId) => {
      if (!this.isServiceRule && srcId && srcId === this.form.controls.dst_peer_id.value) {
        this.form.controls.dst_peer_id.setValue('');
      }
    });

    this.form.controls.dst_peer_id.valueChanges.subscribe((dstId) => {
      if (!this.isServiceRule && dstId && dstId === this.form.controls.src_peer_id.value) {
        this.form.controls.src_peer_id.setValue('');
      }
    });
  }

  ngOnInit(): void {
    const rule = this.data?.rule;
    if (rule) {
      this.isEditMode.set(true);
      this.form.patchValue({
        rule_type: rule.rule_type || 'routing',
        src_peer_id: rule.src_peer_id || '',
        dst_peer_id: rule.dst_peer_id,
        proto: rule.proto || 'tcp',
        listen_port: rule.listen_port ?? rule.port,
        port: rule.port
      });
    }
  }

  get isServiceRule(): boolean {
    return this.form.controls.rule_type.value === 'service';
  }

  get hasSamePeer(): boolean {
    if (this.isServiceRule) return false;
    const src = this.form.controls.src_peer_id.value;
    const dst = this.form.controls.dst_peer_id.value;
    return Boolean(src && dst && src === dst);
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  onSubmit(): void {
    if (this.form.invalid || this.isSubmitting()) {
      this.form.markAllAsTouched();
      return;
    }

    const raw = this.form.getRawValue();
    if (raw.rule_type === 'routing' && raw.src_peer_id === raw.dst_peer_id) {
      this.notificationService.error(
        this.translate.instant('RULES.MANAGEMENT.ERRORS.SAME_PEER')
      );
      return;
    }

    const payload: AccessRuleCreateRequest = {
      rule_type: raw.rule_type,
      src_peer_id: raw.rule_type === 'routing' ? raw.src_peer_id : null,
      dst_peer_id: raw.dst_peer_id,
      proto: raw.proto,
      listen_port: raw.rule_type === 'service' ? Number(raw.listen_port) : null,
      port: Number(raw.port)
    };

    this.isSubmitting.set(true);
    const request$ =
      this.isEditMode() && this.data.rule?.id
        ? this.ruleService.updateRule(this.data.spaceId, this.data.rule.id, payload)
        : this.ruleService.createRule(this.data.spaceId, payload);

    request$.subscribe({
      next: (saved) => {
        this.isSubmitting.set(false);
        this.notificationService.success(
          this.translate.instant(
            this.isEditMode()
              ? 'RULES.MANAGEMENT.NOTIFICATIONS.UPDATE_SUCCESS'
              : 'RULES.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS'
          )
        );
        this.dialogRef.close(saved);
      },
      error: () => {
        this.isSubmitting.set(false);
      }
    });
  }
}
