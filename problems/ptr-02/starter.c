#include <stdio.h>

void charge(int *battery, int add) {
    // 在这里写
}

int main(void) {
    int battery, add;
    scanf("%d %d", &battery, &add);
    charge(&battery, add);
    printf("%d\n", battery);
    return 0;
}
