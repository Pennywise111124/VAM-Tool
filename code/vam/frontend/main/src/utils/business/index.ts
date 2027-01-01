import { message } from 'ant-design-vue';

export const getBaseUrl = () => {
  const host = location.hostname || location.host;
  const BaseURL = host.indexOf('localhost') >= 0 ? '' : 'https://' + host;

  return BaseURL;
};

export const setDatasetBreadcrumb = (name, type?) => {
  window.sessionStorage.setItem('breadcrumbTitle', name);
  if (type) {
    window.sessionStorage.setItem('breadcrumbType', type);
  }
};

export const handleToast = (list, action) => {
  message.success(
    `${action} ${list.length > 1 ? `${list.length} members` : 'member'} successfully`,
  );
};

export const countFormat = (num) => {
  return num > 999 ? '999+' : num;
};

export const formatEnum = (string) => {
  return string && string.slice
    ? string.slice(0, 1) + string.slice(1, string.length).toLowerCase().split('_').join(' ')
    : '';
};
