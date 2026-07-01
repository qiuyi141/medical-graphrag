<template>
	<view class="container">
		<!-- 搜索框设置 -->
		<view class="nav-header">
			<view :style="{ height: statusBarHeight + 'px' }"></view>
			<view class="search-area">
				<view class="search-bar">
					<uni-icons type="search" size="18" color="#999"></uni-icons>
					<input type="text" placeholder="搜索食谱、食材、疾病饮食" confirm-type="search" />
				</view>
			</view>
		</view>

		<scroll-view scroll-y class="content-body">
			<view class="banner-section">
				<view class="image-placeholder main-banner">
					<view class="banner-text">
						<text class="b-title">今日推荐：地中海饮食</text>
						<text class="b-sub">公认最健康的饮食模式之一</text>
					</view>
				</view>
			</view>

			<view class="category-section">
				<view class="cate-item" v-for="(item, index) in categoryList" :key="index">
					<view class="icon-wrap" :style="{ background: item.bgColor }">
						<image v-if="item.img" :src="item.img" mode="aspectFill"></image>
						<uni-icons v-else :type="item.icon" size="28" color="#fff"></uni-icons>
					</view>
					<text>{{ item.name }}</text>
				</view>
			</view>

			<view class="feature-grid">
				<view class="feature-card diet-loss">
					<view class="card-info">
						<text class="c-title">减肥饮食</text>
						<text class="c-tag">低卡 · 燃脂</text>
					</view>
					<image class="mini-img-placeholder" src="/static/page/slimmingdiet.png"></image>
				</view>
				<view class="feature-card diet-patient">
					<view class="card-info">
						<text class="c-title">患病饮食</text>
						<text class="c-tag">专业 · 避忌</text>
					</view>
					<image class="mini-img-placeholder" src="/static/page/sickendiet.png"></image>
				</view>
			</view>

			<view class="list-title">
				<text>热门食疗方案</text>
				<text class="more">查看更多</text>
			</view>

			<view class="recipe-list">
				<view class="recipe-item" v-for="(recipe, rIdx) in recipeList" :key="rIdx">
					<view class="recipe-img-box">
						<image class="img-placeholder" :src="recipe.img"></image>
						<view class="recipe-tag">{{ recipe.tag }}</view>
					</view>
					<view class="recipe-detail">
						<text class="r-name">{{ recipe.name }}</text>
						<text class="r-desc">{{ recipe.desc }}</text>
						<view class="r-stats">
							<text>🔥 {{ recipe.kcal }} kcal</text>
							<text>⏳ {{ recipe.time }} min</text>
						</view>
					</view>
				</view>
			</view>

			<view class="safe-area-bottom"></view>
		</scroll-view>
	</view>
</template>

<script setup>
	import { BASE_URL } from '@/common/config.js';
	import {
		ref,
		onMounted
	} from 'vue';

	const statusBarHeight = ref(0);

	// 分类数据
	const categoryList = [{
			name: '合理饮食',
			icon: 'shop',
			bgColor: '#42b983',
			img: 'https://ts4.tc.mm.bing.net/th/id/ODL.868e58da37098c8511ed26f99428975f?w=310&h=198&c=7&rs=1&bgcl=fffffe&r=0&o=6&dpr=1.5&pid=AlgoBlockDebug'
		},
		{
			name: '减肥瘦身',
			icon: 'fire-filled',
			bgColor: '#ff9f43',
			img: 'https://ts3.tc.mm.bing.net/th/id/OIP-C.64-C4mK2gfutCZ8AETxhyQHaE7?w=135&h=108&c=7&qlt=90&bgcl=9232e8&r=0&o=6&dpr=1.5&pid=13.1'
		},
		{
			name: '疾病调理',
			icon: 'medkit',
			bgColor: '#45aaf2',
			img: 'https://ts4.tc.mm.bing.net/th/id/OIP-C.HJvxIkKYkJxgWwa19jxmyAHaEU?w=108&h=108&c=1&bgcl=05d2e5&r=0&o=7&dpr=1.5&pid=ImgRC&rm=3'
		},
		{
			name: '营养百科',
			icon: 'info',
			bgColor: '#a55eea',
			img: 'https://ts1.tc.mm.bing.net/th/id/OIP-C.8tUuYW92WUXSTTzSaVhPrQHaE8?w=201&h=128&c=8&rs=1&qlt=90&o=6&dpr=1.5&pid=3.1&rm=2'
		}
	];

	// 食谱模拟数据
	const recipeList = [{
			name: '清蒸柠檬鱼',
			tag: '高蛋白',
			kcal: '245',
			time: '20',
			desc: '低油低盐，适合心血管患者及减肥人群。',
			img:'/static/page/picture1.png'
		},
		{
			name: '五谷杂粮粥',
			tag: '粗纤维',
			kcal: '180',
			time: '40',
			desc: '均衡膳食，提供全天持久能量。',
			img:'/static/page/picture2.png'
		},
		{
			name: '西蓝花虾仁',
			tag: '减脂',
			kcal: '156',
			time: '15',
			desc: '极简烹饪，保留食材本真营养。',
			img:'/static/page/picture3.png'
		}
	];

	onMounted(() => {
		const info = uni.getSystemInfoSync();
		statusBarHeight.value = info.statusBarHeight;
	});
</script>

<style lang="scss">
	.container {
		background-color: #f7f9fb;
		min-height: 100vh;
	}

	/* 导航头 */
	.nav-header {
		background-color: #ffffff;
		position: fixed;
		top: 0;
		left: 0;
		right: 0;
		z-index: 100;

		.search-area {
			padding: 10rpx 30rpx 20rpx;

			.search-bar {
				background-color: #f1f3f5;
				height: 72rpx;
				border-radius: 36rpx;
				display: flex;
				align-items: center;
				padding: 0 30rpx;

				input {
					font-size: 26rpx;
					margin-left: 15rpx;
					flex: 1;
				}
			}
		}
	}

	/* 主体 */
	.content-body {
		height: 100vh;
		box-sizing: border-box;
		padding-top: 180rpx; // 留出头部空间
	}

	/* Banner */
	.banner-section {
		padding: 20rpx 30rpx;

		.main-banner {
			height: 280rpx;
			background: linear-gradient(to right, #42b983, #67c23a);
			border-radius: 24rpx;
			position: relative;

			.banner-text {
				position: absolute;
				bottom: 30rpx;
				left: 30rpx;
				color: #fff;

				.b-title {
					font-size: 34rpx;
					font-weight: bold;
					display: block;
				}

				.b-sub {
					font-size: 24rpx;
					opacity: 0.9;
				}
			}
		}
	}

	/* 金刚区 */
	.category-section {
		display: flex;
		justify-content: space-between;
		padding: 30rpx;

		.cate-item {
			display: flex;
			flex-direction: column;
			align-items: center;

			.icon-wrap {
				width: 100rpx;
				height: 100rpx;
				border-radius: 30rpx;
				display: flex;
				align-items: center;
				justify-content: center;
				margin-bottom: 15rpx;

				image {
					width: 100%;
					height: 100%;
					border-radius: 30rpx;
				}
			}

			text {
				font-size: 24rpx;
				color: #333;
			}
		}
	}

	/* 功能双卡片 */
	.feature-grid {
		display: flex;
		gap: 20rpx;
		padding: 0 30rpx;

		.feature-card {
			flex: 1;
			height: 160rpx;
			border-radius: 20rpx;
			padding: 25rpx;
			display: flex;
			justify-content: space-between;

			.c-title {
				font-size: 30rpx;
				font-weight: bold;
				display: block;
			}

			.c-tag {
				font-size: 22rpx;
				opacity: 0.8;
			}

			.mini-img-placeholder {
				width: 100rpx;
				height: 100rpx;
				background: rgba(255, 255, 255, 0.3);
				border-radius: 12rpx;
			}
		}

		.diet-loss {
			background-color: #fff3e0;
			color: #e67e22;
		}

		.diet-patient {
			background-color: #e3f2fd;
			color: #3498db;
		}
	}

	/* 列表部分 */
	.list-title {
		padding: 40rpx 30rpx 20rpx;
		display: flex;
		justify-content: space-between;
		align-items: flex-end;

		text {
			font-size: 32rpx;
			font-weight: bold;
		}

		.more {
			font-size: 24rpx;
			color: #999;
			font-weight: normal;
		}
	}

	.recipe-list {
		padding: 0 30rpx;

		.recipe-item {
			background: #fff;
			border-radius: 20rpx;
			padding: 20rpx;
			display: flex;
			margin-bottom: 25rpx;

			.recipe-img-box {
				position: relative;

				.img-placeholder {
					width: 180rpx;
					height: 180rpx;
					background: #eee;
					border-radius: 16rpx;
				}

				.recipe-tag {
					position: absolute;
					top: 10rpx;
					left: 10rpx;
					background: rgba(0, 0, 0, 0.5);
					color: #fff;
					font-size: 18rpx;
					padding: 4rpx 10rpx;
					border-radius: 6rpx;
				}
			}

			.recipe-detail {
				margin-left: 20rpx;
				flex: 1;

				.r-name {
					font-size: 30rpx;
					font-weight: bold;
				}

				.r-desc {
					font-size: 24rpx;
					color: #777;
					margin: 10rpx 0;
					display: -webkit-box;
					-webkit-line-clamp: 2;
					-webkit-box-orient: vertical;
					overflow: hidden;
				}

				.r-stats {
					font-size: 22rpx;
					color: #42b983;
					display: flex;
					gap: 20rpx;
				}
			}
		}
	}

	.safe-area-bottom {
		height: 50rpx;
	}

	/* 通用占位背景 */
	.img-placeholder {
		background-color: #ebedf0;
		background-image: linear-gradient(45deg, #f5f5f5 25%, transparent 25%);
		background-size: 20px 20px;
	}
</style>