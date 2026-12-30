<template>
  <div :class="`${prefixCls}`">
    <div class="catalog-tools">
      <slot />
      <CreateCard @click="handleCreate" />
    </div>
    <Card
      v-for="item in props.cardList"
      :key="item.id"
      :bordered="false"
      class="content"
      size="small"
      role="link"
      tabindex="0"
      @click="handleRouter(item)"
      @keydown.enter.self="handleRouter(item)"
    >
      <template #title>
        <Tooltip placement="topLeft" :title="item.name">
          <div class="card__title">{{ item.name }}</div>
        </Tooltip>
      </template>
      <template #extra>
        <!-- 0.3版本取消默认 -->
        <!--  v-if="!item.isDefault" -->
        <div class="more" @click.stop>
          <button type="button" :aria-label="'Actions for ' + item.name" title="More actions">
              <Icon icon="akar-icons:more-horizontal" />
            </button>
          <div class="action-list">
            <button type="button" class="item" @click.stop="handleRename(item)">
              <SvgIcon name="rename" :size="16" class="mr-4px" />
              <span class="text-lg">{{ t('common.renameText') }}</span>
            </button>
            <button type="button" class="item" @click.stop="handleDelete(item)">
              <SvgIcon name="delete" :size="16" class="mr-4px" />
              <span class="text-lg">{{ t('common.delText') }}</span>
            </button>
          </div>
        </div>
      </template>

      <div class="type">
        <span> {{ t('business.ontology.card.type') }}: </span>
        <span>{{ item.type }}</span>
      </div>
      <div class="count">
        <span> {{ t('business.ontology.card.classesCount') }}: </span>
        <span>{{ item.classNum ?? 0 }}</span>
      </div>
      <div class="time">
        <span> {{ t('business.ontology.card.createdTime') }}: </span>
        <span> {{ getDate(item.createdAt) }}</span>
      </div>
    </Card>
  </div>
  <!-- Modal -->
  <RenameModal @register="renameRegister" :id="itemId" :name="itemName" />
  <DeleteModal @register="deleteRegister" :id="itemId" :name="itemName" />
</template>

<script lang="ts" setup>
  import { ref } from 'vue';
  import { useDesign } from '/@/hooks/web/useDesign';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { OntologyListItem } from '/@/api/business/model/ontologyModel';
  import { useGo } from '/@/hooks/web/usePage';
  import { useModal } from '/@/components/Modal';
  import { RouteEnum } from '/@/enums/routeEnum';
  import { getDate } from '/@/utils/business/timeFormater';
  // components
  import { Card, Tooltip } from 'ant-design-vue';
  import Icon, { SvgIcon } from '/@/components/Icon';
  import RenameModal from './RenameModal.vue';
  import DeleteModal from './DeleteModal.vue';
  import CreateCard from './CreateCard.vue';
  // icons
  import CardImage from '/@/assets/images/ontology/cardImage.png';
  import { setDatasetBreadcrumb } from '/@/utils/business';

  const { prefixCls } = useDesign('ontologyCard');
  const { t } = useI18n();
  const go = useGo();
  const [renameRegister, { openModal: openRenameModal }] = useModal();
  const [deleteRegister, { openModal: openDeleteModal }] = useModal();

  const props = defineProps<{
    cardList: OntologyListItem[];
  }>();

  // router to class
  const handleRouter = (item) => {
    setDatasetBreadcrumb(item.name);
    go(`${RouteEnum.ONTOLOGY}/class?id=${item.id}`);
  };
  // rename
  const itemId = ref<number | string>(0);
  const itemName = ref<string>('');
  const handleRename = (item) => {
    itemId.value = item.id;
    itemName.value = item.name;
    openRenameModal(true, { name: item.name, type: item.type });
  };
  // delete
  const handleDelete = async (item) => {
    itemId.value = item.id;
    itemName.value = item.name;
    openDeleteModal();
  };

  /** Create */
  const emits = defineEmits(['create']);
  const handleCreate = () => {
    emits('create');
  };
</script>

<style lang="less" scoped>
  .@{namespace}-ontologyCard {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(~"min(100%, 280px)", 1fr));
    gap: 16px;
    max-width: 1240px;
    margin: auto;
    padding: 8px 8px 24px;
    .catalog-tools { grid-column: 1 / -1; width: 100%; margin: 0; }
    .content {
      min-width: 0;
      padding: 12px 16px 16px;
      border: 1px solid #e2e2e7;
      border-radius: 12px;
      box-shadow: none;
      cursor: pointer;
      &:hover { border-color: #8f8f95; }
      :deep(.ant-card-head) {
        min-height: 32px;
        border: none;
        padding: 0;
        .ant-card-head-title, .ant-card-extra { padding: 0; }
        .ant-card-head-title { white-space: normal; overflow: visible; min-width: 0; }
      }
      .card__title {
        color: #1d1d1f;
        font-size: 17px;
        font-weight: 600;
        line-height: 24px;
        overflow-wrap: anywhere;
        margin-right: 8px;
      }
      :deep(.ant-card-body) { padding: 8px 0 0; }
      .type, .count, .time {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 4px;
        color: #5c5c61;
        font-size: 13px;
        line-height: 24px;
        overflow-wrap: anywhere;
        span:last-child { color: #1d1d1f; font-weight: 600; }
      }
    }
  }
</style>
