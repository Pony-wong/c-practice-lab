#include <stdio.h>

int main(void) {
    int a[2][3] = {{1, 2, 3}, {4, 5, 6}};
    int sum = 0;
    for (int i = 0; i < 2; i++) {
        sum += a[i][i + 1];
    }
    printf("%d %d\n", a[1][0], sum);
    return 0;
}
