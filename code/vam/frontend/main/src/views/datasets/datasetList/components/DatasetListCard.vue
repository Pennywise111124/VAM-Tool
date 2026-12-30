<template>
  <div :class="`${prefixCls}`">
    <RenameModal @register="renameRegister" :id="itemId" :name="data.name" />
    <DeleteModal @register="deleteRegister" :id="itemId" :name="data.name" />
    <div
      class="card-content"
      role="link"
      tabindex="0"
      @keydown.enter.self="handleGo(props.data.id)"
      @click="
        () => {
          handleGo(props.data.id);
        }
      "
    >
      <template v-if="data.datas === null">
        <div class="img-content placeholder">
          <img
            style="width: 100%"
            v-if="data.type === datasetTypeEnum.IMAGE"
            :src="imageEmpty"
            alt=""
          />
          <img
            style="width: 100%"
            v-if="data.type === datasetTypeEnum.LIDAR_FUSION"
            :src="fusionEmpty"
            alt=""
          />
          <img
            style="width: 100%"
            v-if="data.type === datasetTypeEnum.LIDAR_BASIC"
            :src="basicEmpty"
            alt=""
          />
          <img
            style="width: 100%"
            v-if="data.type === datasetTypeEnum.TEXT"
            :src="textEmpty"
            alt=""
          />
        </div>
      </template>
      <template v-else>
        <div class="img-content" v-if="data.type === datasetTypeEnum.IMAGE">
          <div class="img image-loading" v-for="(item, index) in new Array(6)" :key="item">
            <img v-lazyload="getImgUrl(index)" alt="" />
          </div>
        </div>
        <div class="img-content" v-else-if="data.type === datasetTypeEnum.TEXT">
          <img v-lazyload="textImg" alt="" />
        </div>
        <div class="img-content" v-else-if="data.type === datasetTypeEnum.LIDAR_FUSION">
          <div class="wrapper">
            <div class="banner-img image-loading">
              <img class="pcRender" v-lazyload="getPcImgUrl()" alt="" />
            </div>
            <div class="img-fusion-camera image-loading">
              <img
                v-for="(item, index) in new Array(3)"
                :key="item"
                v-lazyload="getLidarImgUrl(index)"
                alt=""
              />
            </div>
          </div>
        </div>
        <div class="img-content" v-else>
          <div class="wrapper">
            <div class="banner-img-full image-loading">
              <img class="pcRender" v-lazyload="getPcImgUrl()" alt="" />
            </div>
          </div>
        </div>
      </template>

      <div class="text-content">
        <div class="flex justify-between gap-16px">
          <div class="name" :title="props.data.name">{{ props.data.name }}</div>
          <div class="more" @click.stop>
            <button type="button" :aria-label="'Actions for ' + props.data.name" title="More actions">
              <Icon icon="akar-icons:more-horizontal" />
            </button>
            <div class="action-list">
              <button type="button"
                class="item"
                @click="
                  (e) => {
                    handleRename(e, props.data);
                  }
                "
              >
                <img class="ml-3 mr-2" src="../../../../assets/icons/rename.svg" alt="" />
                <span class="text-sm">{{ t('common.renameText') }}</span>
              </button>
              <button type="button"
                class="item"
                @click="
                  (e) => {
                    handleDelete(e, props.data);
                  }
                "
              >
                <img
                  class="ml-3 mr-2 color-gray-400"
                  src="../../../../assets/icons/delete.svg"
                  alt=""
                />
                <span class="text-sm text-red-500">{{ t('common.delText') }}</span>
              </button>
            </div>
          </div>
        </div>
        <div class="field" :title="'Items: ' + (props.data.itemCount ?? 0)">
          Items
          <span class="data">{{ calcCount(props.data.itemCount) }} </span>
        </div>
        <div class="type-count">
          <div class="type-item" :title="'Annotated: ' + (props.data.annotatedCount ?? 0)">
            <SvgIcon name="annotated" />
            <span class="data">{{ calcCount(props.data.annotatedCount) }}</span>
          </div>
          <div class="type-item" :title="'Not annotated: ' + (props.data.notAnnotatedCount ?? 0)">
            <SvgIcon name="notAnnotated" />
            <span class="data">{{ calcCount(props.data.notAnnotatedCount) }}</span>
          </div>
          <div class="type-item" :title="'Invalid: ' + (props.data.invalidCount ?? 0)">
            <SvgIcon name="invalid" />
            <span class="data">{{ calcCount(props.data.invalidCount) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { ref } from 'vue';
  import RenameModal from './RenameModal.vue';
  import DeleteModal from './DeleteModal.vue';
  import { useModal } from '/@/components/Modal';
  import { defineProps } from 'vue';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { useDesign } from '/@/hooks/web/useDesign';
  import { useGo } from '/@/hooks/web/usePage';
  import { RouteEnum } from '/@/enums/routeEnum';
  import { DatasetListItem, datasetTypeEnum } from '/@/api/business/model/datasetModel';
  import fusionBanner from '/@/assets/images/dataset/fusion-banner.png';
  import bannerFull from '/@/assets/images/dataset/dataset-card-banner-full.png';
  import placeImg from '/@/assets/images/placeImg.png';
  import placeImgSm from '/@/assets/images/placeImg_sm.png';
  import basicEmpty from '/@/assets/images/dataset/basicEmpty.png';
  import fusionEmpty from '/@/assets/images/dataset/fusionEmpty.png';
  import imageEmpty from '/@/assets/images/dataset/imageEmpty.png';
  import textEmpty from '/@/assets/images/dataset/textEmpty.png';
  import textImg from '/@/assets/images/dataset/textImg.png';
  import Icon, { SvgIcon } from '/@/components/Icon';
  import { setDatasetBreadcrumb } from '/@/utils/business';
  const [renameRegister, { openModal: openRenameModal }] = useModal();
  const [deleteRegister, { openModal: openDeleteModal }] = useModal();
  const { t } = useI18n();
  const { prefixCls } = useDesign('card');
  type Props = {
    data: DatasetListItem;
  };
  const regLidar = new RegExp(/point(_?)cloud/i);
  const regImage = new RegExp(/image/i);
  const getLidarImgUrl = (index: number) => {
    const content = props.data.datas && props.data.datas[0]?.content;
    if (content && content[0] && content[0].files) {
      const files = content.filter((record) => regImage.test(record.name))[index]?.files;
      if (files && files[0].file) {
        const file = files[0].file;
        return file.mediumThumbnail?.url || file.url || placeImgSm;
      }
    } else {
      const file = content && content[0] && content[0].file;
      return file?.mediumThumbnail?.url || file?.url || placeImgSm;
    }
    return placeImgSm;
  };

  const calcCount = (num) => {
    if (num > 1000000000) {
      return `${(num / 1000000000).toFixed(2)} B`;
    } else if (num > 1000000) {
      return `${(num / 1000000).toFixed(2)} M`;
    }
    return num || 0;
  };

  const getImgUrl = (index) => {
    const files = props.data.datas || [];
    const file = files[index]?.content[0]?.file ?? files[index]?.content[0]?.files?.[0]?.file;
    return file?.mediumThumbnail?.url || file?.url || placeImg;
  };

  const getPcImgUrl = () => {
    const placeImgType =
      props.data?.type === datasetTypeEnum.LIDAR_BASIC ? bannerFull : fusionBanner;
    const pc = props.data.datas[0]?.content.filter((item) => regLidar.test(item.name))[0];
    return (pc && pc.files && pc?.files[0].file?.renderImage?.url) || placeImgType;
  };

  const itemId = ref();
  const itemName = ref();
  const props = defineProps<Props>();
  // const emit = defineEmits(['fetchList', 'closeCreateModal']);
  const go = useGo();
  const handleGo = (id) => {
    setDatasetBreadcrumb(props.data.name, props.data.type);
    go(`${RouteEnum.DATASETS}/data?id=${id}`);
  };
  const handleRename = (e, data) => {
    e.stopPropagation();
    itemId.value = data.id;
    itemName.value = data.name;
    openRenameModal();
  };
  const handleDelete = async (e, data) => {
    e.stopPropagation();
    itemId.value = data.id;
    itemName.value = data.name;
    openDeleteModal();
  };
</script>
<style lang="less" scoped>
  .card-content {
    height: 100%;
    display: flex;
    flex-direction: column;
    background: white;
    border: 1px solid #e2e2e7;
    border-radius: 12px;
    cursor: pointer;
    &:hover { border-color: #8f8f95; }
  }
  .img-content {
    display: flex;
    flex-wrap: wrap;
    width: 100%;
    aspect-ratio: 1.65;
    overflow: hidden;
    border-radius: 11px 11px 0 0;
    background: #f5f5f7;
    img { display: block; width: 100%; height: 100%; object-fit: cover; }
    &.placeholder img { object-fit: contain; }
    .img { width: 33.333%; height: 50%; }
    .wrapper { width: 100%; height: 100%; display: flex; }
    .banner-img { flex: 1; min-width: 0; }
    .banner-img-full { width: 100%; }
    .img-fusion-camera {
      width: 33.333%;
      img { height: 33.333%; }
    }
  }
  .text-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    padding: 12px 16px 16px;
    color: #5c5c61;
    font-size: 13px;
    .name {
      min-width: 0;
      padding-top: 4px;
      overflow-wrap: anywhere;
      font-size: 17px;
      font-weight: 600;
      line-height: 24px;
      color: #1d1d1f;
    }
    .field { margin-top: auto; padding: 4px 0 8px; }
    .data { color: #1d1d1f; font-weight: 600; }
    .type-count, .type-item { display: flex; align-items: center; gap: 4px; }
    .type-count { flex-wrap: wrap; gap: 8px 16px; }
  }
</style>
