// Content for the Terms / Privacy / FAQs / About / Return Policy pages.
// `\n` inside a TOC label forces a line break (the design wraps some long titles).
// These are used only when the backend CMS has no published content for the page.

const updated = 'March 1, 2023'

export const legalPages = {
  terms: {
    title: 'Terms & Conditions',
    updated,
    toc: [
      'Introduction',
      'Use of the Site',
      'Purchases & Payments',
      'Shipping & Delivery',
      'Returns & Exchanges',
      'Privacy & Security',
      'Intellectual Property',
      'Limitation of Liability',
      'User Responsibilities',
      'Governing Law',
      'Changes to the Terms',
      'Contact Information',
    ],
    paragraphs: [
      'These Terms & Conditions govern your use of the site and outline the rights and responsibilities of both the users and the company. By accessing the site, you agree to follow the guidelines regarding purchases, payments, shipping, and returns. We ensure that your privacy and data security are safeguarded, and we maintain strict policies on the protection and usage of personal information. All intellectual property on the site remains the sole property of the company and cannot be reproduced or used without prior permission.',
      'Additionally, the terms limit the company’s liability in the event of any issues or damages arising from the use of the site. Disputes will be handled under the governing law specified within the terms. Users will be informed of any changes or updates to these terms as needed, and the process for making such changes is also described. If you have any concerns or questions, our contact information is provided for further assistance.',
    ],
  },

  privacy: {
    title: 'Privacy Policy',
    updated,
    toc: [
      'Introduction',
      'Information We Collect',
      'How We Use Your Information',
      'How We Share Your\nInformation',
      'Data Security',
      'Cookies and Tracking',
      'Technologies',
      'Your Data Rights',
      'Third-Party Links',
      'Data Retention',
      'Changes to the Privacy Policy',
      'Contact Information',
    ],
    paragraphs: [
      'Our Privacy Policy outlines how we collect, use, and protect your personal information when you engage with our services. We gather various types of information, such as personal details and usage data, to improve user experience and deliver tailored services. This policy also explains how we may share your information with trusted third parties and the steps we take to ensure your data is secure. Furthermore, we detail how cookies and other tracking technologies help us understand user behavior, enhance site functionality, and personalize content.',
      'We respect your privacy and are committed to safeguarding your data in compliance with relevant laws. You have rights over your personal information, including access, correction, or deletion requests, which we honor in accordance with applicable regulations. Our policy also explains how long we retain your data and the steps to take if you wish to opt out of certain data processing practices. For any questions or concerns regarding our privacy practices, we provide clear contact information for support.',
    ],
  },

  about: {
    title: 'About AFRIVA',
    updated,
    toc: ['Our Story', 'What We Offer', 'Our Promise'],
    paragraphs: [
      'AFRIVA is an online clothing store built around one idea: finding clothes that match your style should feel simple, honest, and enjoyable. We curate everyday apparel across casual, formal, party, and gym collections for men, women, and kids.',
      'Every product page shows the actual price, available colors and sizes, customer reviews, and real product photography uploaded by our team, so you know exactly what you are ordering before you add it to your cart.',
      'We work to keep stock accurate, shipping transparent, and returns straightforward. If you need help with an order, our support team is one message away.',
    ],
  },

  faqs: {
    title: 'Frequently Asked Questions',
    updated,
    toc: [],
    paragraphs: [],
  },

  returns: {
    title: 'Return Policy',
    updated,
    toc: ['Returns Window', 'Eligible Items', 'How to Start a Return'],
    paragraphs: [
      'We accept returns within 14 days of delivery for eligible items that are unworn, unwashed, and in their original condition with tags attached.',
      'To be eligible for a return, the item must be unused and returned in the same packaging it arrived in. Proof of purchase is required, and some items such as intimate apparel or final-sale products may not be eligible.',
      'To start a return, open the order in your account and submit a return request with the reason and any requested photos. Once approved, we will share return instructions and process your refund after the item is received and inspected.',
    ],
  },
}
