import { defineConfig } from 'vitepress';

const SITE_URL = 'https://liberatti.github.io/linkon/';

const JSON_LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'SoftwareApplication',
      '@id': `${SITE_URL}#software`,
      name: 'LinkOn',
      applicationCategory: 'NetworkingApplication',
      operatingSystem: 'Linux, Docker',
      description: 'WireGuard overlay routing, Space isolation with nftables, and hybrid UDP + WebSocket (wstunnel) connectivity platform.',
      url: SITE_URL,
      image: `${SITE_URL}assets/logo.png`,
      license: 'https://opensource.org/licenses/Apache-2.0',
      softwareVersion: 'v1.0.10',
      author: {
        '@type': 'Person',
        name: 'Gustavo Liberatti',
        url: 'https://github.com/liberatti'
      },
      offers: {
        '@type': 'Offer',
        price: '0',
        priceCurrency: 'USD'
      }
    },
    {
      '@type': 'WebSite',
      '@id': `${SITE_URL}#website`,
      url: SITE_URL,
      name: 'LinkOn',
      description: 'WireGuard Hub-and-Spoke Overlay Routing & wstunnel Documentation.',
      inLanguage: ['en-US', 'pt-BR'],
      publisher: {
        '@type': 'Person',
        name: 'Gustavo Liberatti'
      }
    }
  ]
};

export default defineConfig({
  base: '/linkon/',
  outDir: '../dist',
  cleanUrls: true,
  lastUpdated: false,
  sitemap: {
    hostname: SITE_URL
  },

  head: [
    ['link', { rel: 'icon', type: 'image/x-icon', href: '/linkon/favicon.ico' }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: '/linkon/assets/icon-32x32.png' }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '192x192', href: '/linkon/assets/icon-192x192.png' }],
    ['link', { rel: 'apple-touch-icon', sizes: '180x180', href: '/linkon/assets/icon-180x180.png' }],
    ['meta', { name: 'theme-color', content: '#001b2e' }],
    ['meta', { name: 'robots', content: 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:site_name', content: 'LinkOn' }],
    ['meta', { property: 'og:image', content: `${SITE_URL}assets/logo.png` }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ['meta', { name: 'twitter:image', content: `${SITE_URL}assets/logo.png` }],
    ['script', { type: 'application/ld+json' }, JSON.stringify(JSON_LD)]
  ],

  transformPageData(pageData) {
    const canonicalPath = pageData.relativePath
      .replace(/(^|\/)index\.md$/, '$1')
      .replace(/\.md$/, '');
    const pageUrl = `${SITE_URL}${canonicalPath}`;
    const baseRel = canonicalPath.replace(/^pt\/?/, '');
    const enUrl = `${SITE_URL}${baseRel}`;
    const ptUrl = `${SITE_URL}pt/${baseRel}`;
    const isPt = pageData.relativePath.startsWith('pt/');
    const defaultTitle = 'LinkOn — WireGuard Overlay Routing & wstunnel Platform';
    const defaultDesc = isPt
      ? 'Plataforma de roteamento overlay WireGuard com isolamento por Spaces via nftables e suporte híbrido a UDP padrão e WebSocket (wstunnel).'
      : 'WireGuard overlay routing platform with nftables Space isolation and hybrid standard UDP + WebSocket (wstunnel) transport.';

    const pageTitle = pageData.title ? `${pageData.title} | LinkOn` : defaultTitle;
    const pageDesc = pageData.description || defaultDesc;

    pageData.frontmatter.head ??= [];
    pageData.frontmatter.head.push(
      ['link', { rel: 'canonical', href: pageUrl }],
      ['link', { rel: 'alternate', hreflang: 'en', href: enUrl }],
      ['link', { rel: 'alternate', hreflang: 'pt-BR', href: ptUrl }],
      ['link', { rel: 'alternate', hreflang: 'x-default', href: enUrl }],
      ['meta', { property: 'og:url', content: pageUrl }],
      ['meta', { property: 'og:title', content: pageTitle }],
      ['meta', { property: 'og:description', content: pageDesc }],
      ['meta', { property: 'og:locale', content: isPt ? 'pt_BR' : 'en_US' }],
      ['meta', { property: 'og:locale:alternate', content: isPt ? 'en_US' : 'pt_BR' }],
      ['meta', { name: 'twitter:title', content: pageTitle }],
      ['meta', { name: 'twitter:description', content: pageDesc }]
    );
  },

  themeConfig: {
    logo: { src: '/assets/logo.png', alt: 'LinkOn Logo' },
    siteTitle: 'LinkOn',
    search: {
      provider: 'local'
    },
    socialLinks: [
      { icon: 'github', link: 'https://github.com/liberatti/linkon' }
    ]
  },

  locales: {
    root: {
      label: 'English',
      lang: 'en-US',
      title: 'LinkOn',
      description: 'WireGuard Hub-and-Spoke Overlay Routing & wstunnel Documentation',
      themeConfig: {
        nav: [
          { text: 'User Guide', link: '/guide/getting-started' },
          { text: 'Releases', link: 'https://github.com/liberatti/linkon/releases' }
        ],
        sidebar: [
          {
            text: 'Documentation',
            items: [
              { text: 'Getting Started', link: '/guide/getting-started' },
              { text: 'User Guide', link: '/guide/user-guide' },
              { text: 'WebSocket (wstunnel)', link: '/guide/wstunnel' }
            ]
          }
        ]
      }
    },
    pt: {
      label: 'Português',
      lang: 'pt-BR',
      title: 'LinkOn',
      description: 'Documentação de Roteamento Overlay WireGuard e wstunnel',
      themeConfig: {
        nav: [
          { text: 'Guia do Usuário', link: '/pt/guide/getting-started' },
          { text: 'Releases', link: 'https://github.com/liberatti/linkon/releases' }
        ],
        sidebar: [
          {
            text: 'Documentação',
            items: [
              { text: 'Primeiros Passos', link: '/pt/guide/getting-started' },
              { text: 'Guia do Usuário', link: '/pt/guide/user-guide' },
              { text: 'WebSocket (wstunnel)', link: '/pt/guide/wstunnel' }
            ]
          }
        ]
      }
    }
  }
});
