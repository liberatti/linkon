import { Component, inject } from '@angular/core';
import { HashLocationStrategy, LocationStrategy } from '@angular/common';
import { RouterOutlet } from '@angular/router';
import { TranslateService } from '@ngx-translate/core';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css'],
  providers: [
    { provide: LocationStrategy, useClass: HashLocationStrategy },
    { provide: 'LOCALSTORAGE', useValue: window.localStorage }
  ],
})
export class AppComponent {
  private translate = inject(TranslateService);

  constructor() {
    this.translate.addLangs(['pt_BR', 'en_US']);
    this.translate.setFallbackLang('pt_BR');
    this.translate.use('pt_BR');
  }
}