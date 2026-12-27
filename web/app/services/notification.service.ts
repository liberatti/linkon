import { Injectable } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MultiSnackbarComponent } from 'app/shared/components/multi-snackbar/multi-snackbar.component';

@Injectable({
    providedIn: 'root'
})
export class NotificationService {

    constructor(private snackBar: MatSnackBar) { }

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
            this.snackBar.openFromComponent(MultiSnackbarComponent, {
                data: { messages: message },
                duration,
                panelClass: 'snackbar-error',
                verticalPosition: 'bottom',
                horizontalPosition: 'center'
            });
        } else {
            this.snackBar.open(message, 'Fechar', {
                duration,
                panelClass: 'snackbar-error',
                verticalPosition: 'bottom',
                horizontalPosition: 'center'
            });
        }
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
