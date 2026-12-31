/**
  SPDX-FileCopyrightText: 2026-2027 Univention GmbH
  SPDX-License-Identifier: AGPL-3.0-only
* */

import { sanitizeBackendWidget } from '@/views/selfservice/helper';

describe('sanitizeBackendWidget', () => {
  test('limits jpegPhoto uploads to JPEG, PNG and WebP', () => {
    const widget = sanitizeBackendWidget({
      editable: true,
      readonly: false,
      type: 'ImageUploader',
      syntax: 'jpegPhoto',
      id: 'jpegPhoto',
      label: 'Your picture',
      required: false,
      description: '',
    });

    expect(widget.accept).toBe('image/png,image/jpeg,image/webp');
  });
});
