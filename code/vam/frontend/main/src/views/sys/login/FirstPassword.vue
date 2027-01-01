<template>
  <div class="login-wrapper signIn">
    <div class="wrapper">
      <div class="logo-title">Choose your password</div>
      <div class="info">
        The password from your team lead works only once. Choose your own for {{ account }}.
        <button type="button" class="cursor-pointer link" :disabled="loading" @click="emit('back')">Back to log in</button>
      </div>
      <Form ref="formRef" :model="formData" :rules="rules" layout="vertical" hideRequiredMark @keypress.enter="submit">
        <FormItem label="New password" name="password" extra="8 to 64 characters, with letters and numbers">
          <InputPassword v-model:value="formData.password" :disabled="loading" size="large" autocomplete="new-password" />
        </FormItem>
        <FormItem label="New password again" name="again">
          <InputPassword v-model:value="formData.again" :disabled="loading" size="large" autocomplete="new-password" />
        </FormItem>
        <p v-if="problem" class="problem" role="alert">{{ problem }}</p>
        <Button :size="ButtonSize.LG" type="primary" block :loading="loading" @click="submit">Save and log in</Button>
      </Form>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { reactive, ref } from 'vue';
  import { Form, Input } from 'ant-design-vue';
  import { ButtonSize } from '/@@/Button/typing';
  import Button from '/@@/Button/index.vue';
  import { useUserStore } from '/@/store/modules/user';

  const props = defineProps<{ account: string; password: string }>();
  const emit = defineEmits(['back']);
  const FormItem = Form.Item;
  const InputPassword = Input.Password;
  const userStore = useUserStore();
  const formRef = ref();
  const loading = ref(false);
  const problem = ref('');
  const formData = reactive({ password: '', again: '' });
  const refuse = (wrong: () => boolean, message: string) => ({
    trigger: 'blur',
    validator: () => (wrong() ? Promise.reject(message) : Promise.resolve()),
  });
  const rules = {
    password: [
      refuse(() => !/^(?=.*[a-zA-Z])(?=.*\d).{8,64}$/.test(formData.password), 'Use 8 to 64 characters with letters and numbers'),
      // Requests of this page are sent without them, so the saved password would be another one.
      refuse(() => formData.password !== formData.password.trim(), 'Remove the space at the start or the end'),
      refuse(() => formData.password === props.password, 'Choose a password other than the one from your lead'),
    ],
    again: [refuse(() => formData.again !== formData.password, 'The two passwords are not the same')],
  };

  async function submit() {
    if (loading.value) return;
    loading.value = true;
    problem.value = '';
    try {
      if (!(await formRef.value.validate().catch(() => null))) return;
      await userStore.chooseFirstPassword({
        username: props.account,
        password: props.password,
        newPassword: formData.password,
      });
    } catch (e: any) {
      // Without an answer, or when the old password no longer works, an earlier try may have saved the new one.
      problem.value =
        e?.code === 'PARAM_ERROR'
          ? 'This password was not accepted. Use 8 to 64 characters with letters and numbers.'
          : 'Your new password may be saved already. Go back and log in with it. If that fails, use the one from your lead again.';
    } finally {
      loading.value = false;
    }
  }
</script>
<style scoped>
  .problem {
    color: #b42318;
  }
</style>
