/*
 * SPDX-FileCopyrightText: 2021-2027 Univention GmbH
 * SPDX-License-Identifier: AGPL-3.0-only
 */
declare module '*.vue' {
  import { defineComponent } from 'vue';

  const component: ReturnType<typeof defineComponent>;
  export default component;
}
