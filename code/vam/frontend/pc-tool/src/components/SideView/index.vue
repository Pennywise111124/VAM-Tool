<template>
    <div class="side-view-wrap">
        <View axis="z" />
        <View axis="-y" />
        <View axis="-x" />
    </div>
</template>

<script setup lang="ts">
    import View from './view.vue';
</script>

<style lang="less">
    .side-view-wrap {
        height: 100%;
        display: flex;
        padding: 0;
        background: black;

        .side-view {
            flex: 1;
            min-width: 0;
            border-right: 3px solid #3a393e;
            &:last-child {
                border-right: none;
            }
        }
    }
</style>
