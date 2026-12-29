import { Injectable, Injector } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';
import { TranslateService } from '@ngx-translate/core';
import { APIErrorResponse } from 'app/models/shared';
import { MultiSnackbarComponent } from 'app/shared/components/multi-snackbar/multi-snackbar.component';

@Injectable({
    providedIn: 'root'
})
export class NotificationService {

    constructor(
        private snackBar: MatSnackBar,
        private injector: Injector
    ) { }

    public success(message: string, duration = 4000) {
        this.snackBar.open(message, 'OK', {
            duration,
            panelClass: 'snackbar-success',
            verticalPosition: 'bottom',
            horizontalPosition: 'center'
        });
    }

    public error(message: string | string[], duration = 5000) {
        if (Array.isArray(message)) {
            const detailsObj: Record<string, string[]> = {};
            message.forEach((msg, idx) => {
                const parts = msg.trim().split('on ');
                const fieldName = parts.length > 1 ? parts[1].trim() : `error_${idx + 1}`;
                detailsObj[fieldName] = [msg.trim()];
            });
            this.snackBar.openFromComponent(MultiSnackbarComponent, {
                data: {
                    messages: message,
                    errorData: {
                        code: 400,
                        message: 'Validation Error',
                        details: detailsObj
                    }
                },
                duration,
                panelClass: 'snackbar-error',
                verticalPosition: 'bottom',
                horizontalPosition: 'center'
            });
        } else {
            const closeLabel = this.injector.get(TranslateService).instant('ACTIONS.CLOSE') || 'OK';
            this.snackBar.open(message, closeLabel, {
                duration,
                panelClass: 'snackbar-error',
                verticalPosition: 'bottom',
                horizontalPosition: 'center'
            });
        }
    }

    public openErrorSnackBar(error: APIErrorResponse, duration = 8000) {
        const title = `[${error.code || 400}] ${error.message || 'Validation Error'}`;
        this.snackBar.openFromComponent(MultiSnackbarComponent, {
            data: { message: title, errorData: error },
            duration,
            panelClass: 'snackbar-error',
            verticalPosition: 'bottom',
            horizontalPosition: 'center'
        });
    }

    public warning(message: string, duration = 4500) {
        this.snackBar.open(message, 'OK', {
            duration,
            panelClass: 'snackbar-warning',
            verticalPosition: 'bottom',
            horizontalPosition: 'center'
        });
    }

    public info(message: string, duration = 3500) {
        this.snackBar.open(message, 'OK', {
            duration,
            panelClass: 'snackbar-info',
            verticalPosition: 'bottom',
            horizontalPosition: 'center'
        });
    }

    public openSnackBar(message: string | string[]) {
        this.error(message);
    }
}
